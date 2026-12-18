"""Privacy lifecycle: explicit holds, scoped export and deferred erasure.

Retention approval is an operator decision. Never infer it from account closure.
"""
import time
from fastapi import HTTPException


def init_lifecycle_schema(cur):
    cur.execute('ALTER TABLE users ADD COLUMN IF NOT EXISTS account_closed BOOLEAN NOT NULL DEFAULT FALSE')
    cur.execute('ALTER TABLE users ADD COLUMN IF NOT EXISTS adult_confirmed BOOLEAN NOT NULL DEFAULT FALSE')
    cur.execute("""CREATE TABLE IF NOT EXISTS privacy_erasure_jobs (
        id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
        status TEXT NOT NULL DEFAULT 'awaiting_review', requested_at BIGINT NOT NULL,
        eligible_at BIGINT, approved_by INTEGER REFERENCES users(id),
        retention_basis TEXT NOT NULL DEFAULT '', legal_hold BOOLEAN NOT NULL DEFAULT FALSE,
        processors_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
        backups_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
        completed_at BIGINT, updated_at BIGINT NOT NULL
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS privacy_access_events (
        id BIGSERIAL PRIMARY KEY, actor_id INTEGER REFERENCES users(id),
        action TEXT NOT NULL, subject_id INTEGER, created_at BIGINT NOT NULL
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS privacy_retention_policy (
        singleton BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK(singleton),
        usage_days INTEGER NOT NULL CHECK(usage_days >= 365),
        request_days INTEGER NOT NULL CHECK(request_days >= 365),
        security_days INTEGER NOT NULL CHECK(security_days >= 365),
        approved_by INTEGER REFERENCES users(id), basis TEXT NOT NULL,
        approved_at BIGINT NOT NULL
    )""")


def audit(cur, actor, action, subject=None):
    cur.execute('INSERT INTO privacy_access_events (actor_id, action, subject_id, created_at) VALUES (%s,%s,%s,%s)',
                (actor, action, subject, int(time.time())))


def rows(cur):
    columns = [col[0] for col in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def export_account(cur, uid):
    # Section 11: explicit projections exclude password/token/key material and other members.
    data = {}
    queries = {
        'profile': ('SELECT id, email, name, role, email_verified, created_at, processing_withdrawn, account_closed, adult_confirmed FROM users WHERE id=%s', (uid,)),
        'history': ('SELECT id, source_lang, target_lang, input_chars, output_chars, credits_charged, model, processing_ms, status, created_at FROM translation_history WHERE user_id=%s', (uid,)),
        'usage': ('SELECT id, model, source_lang, target_lang, input_tokens, output_tokens, credits_charged, processing_ms, status, created_at FROM usage_logs WHERE user_id=%s', (uid,)),
        'api_key_metadata': ('SELECT name, is_active, rate_limit_per_min, last_used_at, created_at FROM api_keys WHERE user_id=%s', (uid,)),
        'wallet': ('SELECT id, balance, total_granted, total_purchased, total_used FROM credit_wallets WHERE user_id=%s', (uid,)),
        'transactions': ('SELECT t.id, t.type, t.amount, t.balance_after, t.created_at FROM credit_transactions t JOIN credit_wallets w ON t.wallet_id=w.id WHERE w.user_id=%s', (uid,)),
        'payments': ('SELECT p.id, p.payment_id, p.order_id, p.event_type, p.amount_inr, p.created_at FROM payment_events p JOIN credit_wallets w ON p.wallet_id=w.id WHERE w.user_id=%s', (uid,)),
        'subscriptions': ('SELECT id, subscription_type, billing_cycle, status, current_period_start, current_period_end FROM subscriptions WHERE user_id=%s', (uid,)),
        'organisation_memberships': ('SELECT org_id, role, created_at FROM organization_members WHERE user_id=%s', (uid,)),
        'owned_organisations': ('SELECT id, name, billing_email, gst_number, created_at FROM organizations WHERE owner_user_id=%s', (uid,)),
        'documents': ('SELECT id, original_name, file_type, status, created_at FROM documents WHERE user_id=%s', (uid,)),
        'requests': ('SELECT id, kind, details, status, response, created_at, due_at FROM privacy_requests WHERE user_id=%s', (uid,)),
        'acknowledgments': ('SELECT notice_version, method, created_at FROM privacy_acknowledgments WHERE user_id=%s', (uid,)),
        'notifications': ('SELECT type, title, body, is_read, created_at FROM notifications WHERE user_id=%s', (uid,)),
    }
    for category, (sql, args) in queries.items():
        cur.execute(sql, args); data[category] = rows(cur)
    data['scope'] = 'Application records linked to this account; organisation-wide records and external processor records require review.'
    audit(cur, uid, 'account_export', uid)
    return data


def close_account(cur, uid):
    cur.execute('SELECT id FROM users WHERE id=%s FOR UPDATE', (uid,))
    if not cur.fetchone(): raise HTTPException(404, 'Account not found')
    # Do not silently revoke other members or destroy shared organisation data.
    cur.execute('SELECT id FROM organizations WHERE owner_user_id=%s', (uid,))
    if cur.fetchone(): raise HTTPException(409, 'Transfer organisation ownership before closing your account. Submit an erasure request for operator assistance.')
    cur.execute("SELECT id FROM subscriptions WHERE user_id=%s AND status IN ('active','trialing') AND razorpay_subscription_id IS NOT NULL", (uid,))
    if cur.fetchone(): raise HTTPException(409, 'Cancel your recurring subscriptions in Billing before closing your account.')
    cur.execute('UPDATE users SET account_closed=TRUE, processing_withdrawn=TRUE WHERE id=%s', (uid,))
    cur.execute('UPDATE api_keys SET is_active=0 WHERE user_id=%s', (uid,))
    cur.execute('DELETE FROM password_reset_tokens WHERE user_id=%s', (uid,))
    now = int(time.time())
    cur.execute("""INSERT INTO privacy_erasure_jobs (user_id,requested_at,updated_at)
        VALUES (%s,%s,%s) ON CONFLICT (user_id) DO NOTHING RETURNING id""", (uid,now,now))
    audit(cur, uid, 'account_closed', uid)
    return {'status':'closed', 'detail':'Access disabled. Erasure is queued for retention, processor and backup review.'}


def run_retention(conn, now=None):
    """Purge only under a recorded approved policy; skip subjects with holds."""
    now = int(time.time()) if now is None else now
    cur = conn.cursor()
    cur.execute('SELECT pg_try_advisory_xact_lock(7041601)')
    if not cur.fetchone()[0]: return {'status':'busy'}
    cur.execute('SELECT usage_days, request_days, security_days FROM privacy_retention_policy WHERE singleton=TRUE')
    policy = cur.fetchone()
    if not policy: return {'status':'awaiting_policy_approval'}
    counts = {}
    for table, column, days, subject in [
        ('translation_history','created_at',policy[0],'user_id'),
        ('usage_logs','created_at',policy[0],'user_id'),
        ('privacy_requests','updated_at',policy[1],'user_id'),
        ('privacy_access_events','created_at',policy[2],'subject_id'),
    ]:
        extra = " AND status IN ('completed','declined')" if table == 'privacy_requests' else ''
        cur.execute(f'''DELETE FROM {table} t WHERE {column} < %s {extra}
            AND NOT EXISTS (SELECT 1 FROM privacy_erasure_jobs j WHERE j.user_id=t.{subject} AND j.legal_hold)''',
            (now - days * 86400,))
        counts[table] = cur.rowcount
    # Legacy key-linked logs get the same cutoff and hold protection.
    cur.execute('''DELETE FROM translation_logs t WHERE timestamp < %s AND NOT EXISTS (
        SELECT 1 FROM api_keys k JOIN privacy_erasure_jobs j ON j.user_id=k.user_id
        WHERE k.key=t.api_key AND j.legal_hold)''', (now - policy[0]*86400,))
    counts['translation_logs'] = cur.rowcount
    audit(cur, None, 'scheduled_retention')
    return {'status':'complete', 'deleted':counts}


def erase_eligible_account(cur, job_id, actor):
    cur.execute('''SELECT user_id, eligible_at, legal_hold, processors_confirmed, backups_confirmed, status, approved_by, retention_basis
        FROM privacy_erasure_jobs WHERE id=%s FOR UPDATE''', (job_id,))
    row = cur.fetchone()
    if not row: raise HTTPException(404,'Erasure job not found')
    uid, eligible, hold, processors, backups, status, approved_by, basis = row
    if status == 'completed': return {'status':'completed'}
    if hold or not eligible or eligible > int(time.time()) or not processors or not backups or not approved_by or not basis.strip():
        raise HTTPException(409,'Retention, legal hold, processor or backup requirements are unresolved')
    cur.execute('SELECT account_closed FROM users WHERE id=%s FOR UPDATE',(uid,))
    if not cur.fetchone()[0]: raise HTTPException(409,'Close account before erasure')
    cur.execute('SELECT id FROM organizations WHERE owner_user_id=%s',(uid,))
    if cur.fetchone(): raise HTTPException(409,'Transfer organisation ownership first')
    cur.execute('SELECT id FROM documents WHERE user_id=%s AND storage_key IS NOT NULL',(uid,))
    if cur.fetchone(): raise HTTPException(409,'Erase document storage objects and clear storage references first')
    # Financial records remain linked to a closed tombstone under separate retention.
    # They are pseudonymised, never described as anonymous or fully erased.
    cur.execute('''DELETE FROM translation_logs WHERE api_key IN (SELECT key FROM api_keys WHERE user_id=%s)''',(uid,))
    cur.execute('''UPDATE usage_logs SET api_key=NULL,error_message=NULL WHERE api_key IN (SELECT key FROM api_keys WHERE user_id=%s)''',(uid,))
    for table in ['translation_history','usage_logs','documents','notifications','password_reset_tokens','privacy_acknowledgments','privacy_requests','organization_members']:
        cur.execute(f'DELETE FROM {table} WHERE user_id=%s',(uid,))
    cur.execute('DELETE FROM api_keys WHERE user_id=%s',(uid,))
    cur.execute('DELETE FROM support_notes WHERE target_user_id=%s',(uid,))
    cur.execute('DELETE FROM referrals WHERE referrer_user_id=%s OR referred_user_id=%s',(uid,uid))
    cur.execute('''UPDATE credit_transactions SET description=NULL WHERE wallet_id IN
        (SELECT id FROM credit_wallets WHERE user_id=%s)''',(uid,))
    cur.execute('''UPDATE payment_events SET raw_payload=NULL,api_key=NULL WHERE wallet_id IN
        (SELECT id FROM credit_wallets WHERE user_id=%s)''',(uid,))
    cur.execute("UPDATE users SET email=%s,name=NULL,password_hash='!closed',referral_code=NULL,email_verified=0 WHERE id=%s",
                (f'closed-{uid}@erased.invalid',uid))
    now=int(time.time())
    cur.execute("UPDATE privacy_erasure_jobs SET status='completed', completed_at=%s,updated_at=%s WHERE id=%s",(now,now,job_id))
    audit(cur,actor,'eligible_account_erased',uid)
    return {'status':'completed','detail':'Eligible application records erased. Closed account tombstone and restricted financial/security records remain under their separate retention obligations.'}
