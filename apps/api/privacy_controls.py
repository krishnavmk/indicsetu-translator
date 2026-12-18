"""DPDP readiness controls; infrastructure and operational duties remain separate."""
import time
import os
import re
from privacy_incidents import init_incident_schema
from privacy_lifecycle import (init_lifecycle_schema, export_account, close_account,
                               run_retention, erase_eligible_account, audit)
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

NOTICE_VERSION = "2026-10-16"


def validate_public_privacy_configuration(is_production):
    if not is_production:
        return
    if not os.environ.get('PRIVACY_OPERATOR_NAME','').strip():
        raise RuntimeError('Set the verified public PRIVACY_OPERATOR_NAME before production startup')
    address=os.environ.get('PRIVACY_CONTACT_EMAIL','').strip()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',address):
        raise RuntimeError('Set a monitored PRIVACY_CONTACT_EMAIL before production startup')
    origins=[o.strip() for o in os.environ.get('ALLOWED_ORIGINS','').split(',') if o.strip()]
    if not origins or any(not o.startswith('https://') or '*' in o for o in origins):
        raise RuntimeError('Production requires explicit HTTPS ALLOWED_ORIGINS')
    if os.environ.get('PRIVACY_ADULT_ONLY','true').lower()!='true':
        raise RuntimeError('Child accounts cannot be enabled until verified guardian consent exists')


def init_privacy_schema(cursor):
    init_lifecycle_schema(cursor)
    init_incident_schema(cursor)
    cursor.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS processing_withdrawn BOOLEAN NOT NULL DEFAULT FALSE")
    cursor.execute("""CREATE TABLE IF NOT EXISTS privacy_acknowledgments (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        notice_version TEXT NOT NULL, method TEXT NOT NULL,
        created_at INTEGER NOT NULL
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS privacy_requests (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        kind TEXT NOT NULL CHECK (kind IN ('access','correction','erasure','grievance','nomination','withdrawal')),
        details TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open','in_review','completed','declined')),
        response TEXT NOT NULL DEFAULT '',
        created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
        due_at INTEGER NOT NULL
    )""")
    cursor.execute("CREATE INDEX IF NOT EXISTS privacy_requests_user ON privacy_requests(user_id, created_at)")


def record_acknowledgment(cursor, user_id):
    # Sections 5–6: version and affirmative method; no IP/device collection needed.
    cursor.execute("""INSERT INTO privacy_acknowledgments
        (user_id, notice_version, method, created_at) VALUES (%s, %s, %s, %s)""",
        (user_id, NOTICE_VERSION, 'signup_checkbox', int(time.time())))


def ensure_processing_allowed(conn, user_id=None, org_id=None):
    cursor = conn.cursor()
    if not user_id and not org_id:
        raise HTTPException(403, 'A registered account is required for translation')
    if org_id:
        cursor.execute("""SELECT u.processing_withdrawn OR u.account_closed FROM users u
            JOIN organizations o ON o.owner_user_id = u.id WHERE o.id = %s""", (org_id,))
        row = cursor.fetchone()
        if not row or row[0]:
            raise HTTPException(403, "Organisation processing is unavailable or withdrawn")
    if user_id:
        cursor.execute("SELECT processing_withdrawn OR account_closed FROM users WHERE id = %s", (user_id,))
        row = cursor.fetchone()
        if not row or row[0]:
            raise HTTPException(403, "Processing is unavailable or withdrawn. You can still use Privacy & rights.")
    # Section 5: existing accounts must see the current notice before new processing.
    subject=user_id
    if not subject and org_id:
        cursor.execute('SELECT owner_user_id FROM organizations WHERE id=%s',(org_id,))
        owner=cursor.fetchone(); subject=owner[0] if owner else None
    cursor.execute('SELECT notice_version FROM privacy_acknowledgments WHERE user_id=%s ORDER BY created_at DESC,id DESC LIMIT 1',(subject,))
    acknowledgment=cursor.fetchone()
    if not acknowledgment or acknowledgment[0]!=NOTICE_VERSION:
        raise HTTPException(403,'Review the current notice in Privacy & rights before translating')
    if os.environ.get('PRIVACY_ADULT_ONLY','true').lower()=='true':
        cursor.execute('SELECT adult_confirmed FROM users WHERE id=%s',(subject,))
        adult=cursor.fetchone()
        if not adult or not adult[0]:
            raise HTTPException(403,'Confirm adult eligibility in Privacy & rights')


class PrivacyRequest(BaseModel):
    kind: Literal['access', 'correction', 'erasure', 'grievance', 'nomination', 'withdrawal']
    details: str = Field(min_length=1, max_length=4000)


class ProfileCorrection(BaseModel):
    name: str = Field(max_length=100)

class Acknowledgment(BaseModel):
    notice_version: str
    acknowledged: bool
    adult_confirmed: bool = False

class ErasureReview(BaseModel):
    eligible_at: int = Field(gt=0)
    retention_basis: str = Field(min_length=10,max_length=1000)
    legal_hold: bool
    processors_confirmed: bool
    backups_confirmed: bool

class RetentionPolicy(BaseModel):
    usage_days: int = Field(ge=365,le=3650)
    request_days: int = Field(ge=365,le=3650)
    security_days: int = Field(ge=365,le=3650)
    basis: str = Field(min_length=10,max_length=1000)

class PrivacyResolution(BaseModel):
    status: Literal['in_review', 'completed', 'declined']
    response: str = Field(min_length=1, max_length=4000)


def _rows(cursor):
    names = [column[0] for column in cursor.description]
    return [dict(zip(names, row)) for row in cursor.fetchall()]


def privacy_router(connect, current_user, current_admin):
    router = APIRouter()

    @router.get('/v1/privacy/requests')
    def requests(user=Depends(current_user)):
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute("""SELECT id, kind, details, status, response, created_at, updated_at, due_at
                FROM privacy_requests WHERE user_id = %s ORDER BY created_at DESC, id DESC""", (int(user['sub']),))
            return {'items': _rows(cur), 'notice_version': NOTICE_VERSION}
        finally:
            conn.close()

    @router.post('/v1/privacy/requests', status_code=201)
    def submit(req: PrivacyRequest, user=Depends(current_user)):
        if not req.details.strip():
            raise HTTPException(422, 'Describe your request')
        conn = connect()
        try:
            cur = conn.cursor()
            uid = int(user['sub'])
            now = int(time.time())
            # Section 6(4): stop new authenticated translation work on withdrawal.
            # In-flight inference may complete; erasure and legal holds need review.
            if req.kind == 'withdrawal':
                cur.execute('UPDATE users SET processing_withdrawn = TRUE WHERE id = %s', (uid,))
            cur.execute("""INSERT INTO privacy_requests (user_id, kind, details, created_at, updated_at, due_at)
                VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",
                (uid, req.kind, req.details.strip(), now, now, now + 30 * 86400))
            request_id = cur.fetchone()[0]
            conn.commit()
            return {'id': request_id, 'status': 'open', 'due_at': now + 30 * 86400}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @router.post('/v1/privacy/withdraw',status_code=201)
    def withdraw(user=Depends(current_user)):
        return submit(PrivacyRequest(kind='withdrawal',details='Withdraw translation processing.'),user)

    @router.get('/v1/admin/privacy/requests')
    def admin_requests(admin=Depends(current_admin)):
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute("""SELECT id, user_id, kind, details, status, response, created_at, updated_at, due_at
                FROM privacy_requests ORDER BY CASE WHEN status IN ('open','in_review') THEN 0 ELSE 1 END,
                created_at ASC LIMIT 500""")
            return {'items': _rows(cur)}
        finally:
            conn.close()

    @router.patch('/v1/admin/privacy/requests/{request_id}')
    def resolve(request_id: int, req: PrivacyResolution, admin=Depends(current_admin)):
        if not req.response.strip():
            raise HTTPException(422, 'A response is required')
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute("""UPDATE privacy_requests SET status=%s, response=%s, updated_at=%s
                WHERE id=%s RETURNING id""", (req.status, req.response.strip(), int(time.time()), request_id))
            if not cur.fetchone():
                raise HTTPException(404, 'Privacy request not found')
            cur.execute("""INSERT INTO admin_audit_logs (admin_user_id, action, target_type, target_id, notes)
                VALUES (%s, 'privacy_request_response', 'privacy_request', %s, %s)""",
                (int(admin['sub']), request_id, req.status))
            conn.commit()
            return {'id': request_id, 'status': req.status}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @router.get('/v1/privacy/notice')
    def notice():
        return {'version': NOTICE_VERSION, 'adult_only': os.environ.get('PRIVACY_ADULT_ONLY','true').lower()=='true',
                'operator_name': os.environ.get('PRIVACY_OPERATOR_NAME', ''),
                'contact_email': os.environ.get('PRIVACY_CONTACT_EMAIL', ''),
                'recipients': ['Configured hosting and PostgreSQL providers', 'Configured payment providers (Razorpay/Stripe)'],
                'purposes': ['Account and authentication', 'Translation processing', 'Usage billing', 'Privacy rights handling'],
                'retention': 'Translation content is not written to history. Metadata and financial records have separate retention requirements.'}

    @router.get('/v1/privacy/state')
    def state(user=Depends(current_user)):
        conn=connect()
        try:
            cur=conn.cursor()
            cur.execute('SELECT processing_withdrawn, adult_confirmed FROM users WHERE id=%s',(int(user['sub']),))
            row=cur.fetchone()
            cur.execute('SELECT notice_version FROM privacy_acknowledgments WHERE user_id=%s ORDER BY created_at DESC,id DESC LIMIT 1',(int(user['sub']),))
            ack=cur.fetchone()
            return {'processing_withdrawn':row[0], 'adult_confirmed':row[1],
                    'notice_version':NOTICE_VERSION, 'acknowledgment_required':not ack or ack[0]!=NOTICE_VERSION}
        finally: conn.close()

    @router.post('/v1/privacy/acknowledge')
    def acknowledge(req: Acknowledgment,user=Depends(current_user)):
        if not req.acknowledged or req.notice_version!=NOTICE_VERSION:
            raise HTTPException(422,'Read the current privacy notice')
        if os.environ.get("PRIVACY_ADULT_ONLY", "true").lower()=="true" and not req.adult_confirmed:
            raise HTTPException(422,'Read the current notice and confirm adult eligibility')
        conn=connect()
        try:
            cur=conn.cursor(); uid=int(user['sub'])
            record_acknowledgment(cur,uid)
            cur.execute('UPDATE users SET adult_confirmed=%s WHERE id=%s',(req.adult_confirmed,uid))
            # Acknowledgment never silently reverses a withdrawal.
            audit(cur,uid,'privacy_notice_acknowledged',uid); conn.commit()
            return {'status':'acknowledged'}
        except Exception: conn.rollback(); raise
        finally: conn.close()

    @router.get('/v1/privacy/export')
    def export(user=Depends(current_user)):
        from fastapi.responses import JSONResponse
        conn=connect()
        try:
            data=export_account(conn.cursor(),int(user['sub'])); conn.commit()
            return JSONResponse(data,headers={'Cache-Control':'no-store','Content-Disposition':'attachment; filename="indicsetu-account.json"'})
        except Exception: conn.rollback(); raise
        finally: conn.close()

    @router.patch('/v1/privacy/profile')
    def correct(req: ProfileCorrection,user=Depends(current_user)):
        conn=connect()
        try:
            uid=int(user['sub']);cur=conn.cursor()
            cur.execute('UPDATE users SET name=%s WHERE id=%s',(req.name.strip() or None,uid))
            audit(cur,uid,'profile_corrected',uid);conn.commit()
            return {'status':'updated'}
        except Exception: conn.rollback();raise
        finally: conn.close()

    @router.delete('/v1/privacy/account')
    def close(user=Depends(current_user)):
        conn=connect()
        try:
            result=close_account(conn.cursor(),int(user['sub']));conn.commit();return result
        except Exception: conn.rollback();raise
        finally: conn.close()

    @router.get('/v1/admin/privacy/erasure-jobs')
    def erasure_jobs(admin=Depends(current_admin)):
        conn=connect()
        try:
            cur=conn.cursor();cur.execute('SELECT * FROM privacy_erasure_jobs ORDER BY requested_at LIMIT 500')
            return {'items':_rows(cur)}
        finally: conn.close()

    @router.patch('/v1/admin/privacy/erasure-jobs/{job_id}')
    def review_erasure(job_id:int,req:ErasureReview,admin=Depends(current_admin)):
        conn=connect()
        try:
            cur=conn.cursor()
            cur.execute('SELECT pg_advisory_xact_lock(7041601)')
            cur.execute('SELECT requested_at FROM privacy_erasure_jobs WHERE id=%s FOR UPDATE',(job_id,))
            job=cur.fetchone()
            if not job: raise HTTPException(404,'Erasure job not found')
            if req.eligible_at < job[0] + 365 * 86400:
                raise HTTPException(422,'Eligibility must respect the supported minimum retention floor of one year after closure; document any longer applicable period')
            cur.execute("""UPDATE privacy_erasure_jobs SET eligible_at=%s,retention_basis=%s,legal_hold=%s,
                processors_confirmed=%s,backups_confirmed=%s,approved_by=%s,updated_at=%s
                WHERE id=%s AND status!='completed' RETURNING id""",
                (req.eligible_at,req.retention_basis,req.legal_hold,req.processors_confirmed,
                 req.backups_confirmed,int(admin['sub']),int(time.time()),job_id))
            if not cur.fetchone():raise HTTPException(404,'Pending erasure job not found')
            audit(cur,int(admin['sub']),'erasure_review',job_id);conn.commit();return {'status':'reviewed'}
        except Exception:conn.rollback();raise
        finally:conn.close()

    @router.post('/v1/admin/privacy/erasure-jobs/{job_id}/execute')
    def execute_erasure(job_id:int,admin=Depends(current_admin)):
        conn=connect()
        try:
            cur=conn.cursor();cur.execute('SELECT pg_advisory_xact_lock(7041601)')
            result=erase_eligible_account(cur,job_id,int(admin['sub']));conn.commit();return result
        except Exception:conn.rollback();raise
        finally:conn.close()

    @router.put('/v1/admin/privacy/retention-policy')
    def approve_retention(req:RetentionPolicy,admin=Depends(current_admin)):
        conn=connect()
        try:
            cur=conn.cursor()
            cur.execute("""INSERT INTO privacy_retention_policy
                (singleton,usage_days,request_days,security_days,approved_by,basis,approved_at)
                VALUES (TRUE,%s,%s,%s,%s,%s,%s) ON CONFLICT(singleton) DO UPDATE SET
                usage_days=EXCLUDED.usage_days,request_days=EXCLUDED.request_days,
                security_days=EXCLUDED.security_days,approved_by=EXCLUDED.approved_by,
                basis=EXCLUDED.basis,approved_at=EXCLUDED.approved_at""",
                (req.usage_days,req.request_days,req.security_days,int(admin['sub']),req.basis,int(time.time())))
            audit(cur,int(admin['sub']),'retention_policy_approved');conn.commit();return {'status':'approved'}
        except Exception:conn.rollback();raise
        finally:conn.close()

    return router
