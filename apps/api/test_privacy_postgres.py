"""Integration test isolated schema; run only against a disposable/local PostgreSQL instance.
No model loads, real account changes, external payment calls or notification sends.
"""
import ast
import os
from pathlib import Path
import time
import unittest
import uuid
import psycopg2
import jwt
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from privacy_controls import init_privacy_schema, record_acknowledgment, privacy_router, ensure_processing_allowed
from privacy_lifecycle import close_account, run_retention, erase_eligible_account
from privacy_incidents import incident_router

@unittest.skipUnless(os.environ.get('PRIVACY_TEST_DATABASE_URL'), 'Set disposable/local PRIVACY_TEST_DATABASE_URL')
class PostgreSQLPrivacy(unittest.TestCase):
    def setUp(self):
        self.url=os.environ['PRIVACY_TEST_DATABASE_URL']; self.schema='privacy_test_'+uuid.uuid4().hex
        admin=psycopg2.connect(self.url);admin.autocommit=True
        with admin.cursor() as cur: cur.execute('CREATE SCHEMA '+self.schema)
        admin.close()
        self.addCleanup(self.drop_schema)
        def connect():return psycopg2.connect(self.url,options='-c search_path='+self.schema)
        self.connect=connect
        source=ast.parse(Path(__file__).with_name('backend_server.py').read_text())
        init=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='init_db')
        scope={'get_db_connection':connect,'init_privacy_schema':init_privacy_schema,'IS_PROD':True,'os':os,'time':time}
        exec(compile(ast.Module(body=[init],type_ignores=[]),'init_db','exec'),scope);scope['init_db']()
        conn=connect();cur=conn.cursor()
        cur.execute("INSERT INTO users(email,password_hash,role) VALUES ('one@example.invalid','hash','developer') RETURNING id");self.uid=cur.fetchone()[0]
        cur.execute("INSERT INTO users(email,password_hash,role) VALUES ('two@example.invalid','hash','developer') RETURNING id");self.other=cur.fetchone()[0]
        cur.execute("INSERT INTO users(email,password_hash,role) VALUES ('admin@example.invalid','hash','admin') RETURNING id");self.admin=cur.fetchone()[0]
        record_acknowledgment(cur,self.uid);cur.execute("UPDATE users SET adult_confirmed=TRUE WHERE id=%s",(self.uid,));conn.commit();conn.close()
        auth_node=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='get_current_user')
        auth_scope={'get_db_connection':connect,'jwt':jwt,'SECRET_KEY':'synthetic-test-secret-at-least-32-bytes',
                    'ALGORITHM':'HS256','HTTPAuthorizationCredentials':HTTPAuthorizationCredentials,
                    'Depends':Depends,'security':HTTPBearer(auto_error=False),'HTTPException':HTTPException}
        exec(compile(ast.Module(body=[auth_node],type_ignores=[]),'actual_auth','exec'),auth_scope)
        def user(authorization:str=Header('')):
            try:uid=int(authorization.removeprefix('Bearer '))
            except ValueError:raise HTTPException(401)
            token=jwt.encode({'sub':str(uid),'role':'admin','exp':time.time()+60},auth_scope['SECRET_KEY'],algorithm='HS256')
            return auth_scope['get_current_user'](HTTPAuthorizationCredentials(scheme='Bearer',credentials=token))
        def admin_user(authorization:str=Header('')):
            result=user(authorization)
            if result['role']!='admin':raise HTTPException(403)
            return result
        app=FastAPI();app.include_router(privacy_router(connect,user,admin_user));app.include_router(incident_router(connect,admin_user));self.client=TestClient(app)
        self.headers={'Authorization':f'Bearer {self.uid}'};self.admin_headers={'Authorization':f'Bearer {self.admin}'}
    def drop_schema(self):
        conn=psycopg2.connect(self.url);conn.autocommit=True
        with conn.cursor() as cur:cur.execute('DROP SCHEMA '+self.schema+' CASCADE')
        conn.close()
    def test_export_is_scoped_and_excludes_secrets(self):
        res=self.client.get('/v1/privacy/export',headers=self.headers)
        self.assertEqual(res.status_code,200,res.text)
        text=res.text;self.assertNotIn('password_hash',text);self.assertNotIn('two@example.invalid',text)
        self.assertEqual(res.headers['cache-control'],'no-store')
        self.assertEqual(res.json()['profile'][0]['id'],self.uid)
    def test_withdrawal_blocks_processing_but_preserves_rights(self):
        res=self.client.post('/v1/privacy/requests',headers=self.headers,json={'kind':'withdrawal','details':'Stop processing'})
        self.assertEqual(res.status_code,201,res.text)
        conn=self.connect()
        try:
            with self.assertRaises(HTTPException):ensure_processing_allowed(conn,self.uid)
        finally:conn.close()
        self.assertEqual(self.client.get('/v1/privacy/export',headers=self.headers).status_code,200)
    def test_requests_isolated_and_admin_audited(self):
        res=self.client.post('/v1/privacy/requests',headers=self.headers,json={'kind':'access','details':'My records'})
        rid=res.json()['id']
        self.assertEqual(self.client.get('/v1/privacy/requests',headers={'Authorization':f'Bearer {self.other}'}).json()['items'],[])
        self.assertEqual(self.client.get('/v1/admin/privacy/requests',headers=self.headers).status_code,403)
        res=self.client.patch(f'/v1/admin/privacy/requests/{rid}',headers=self.admin_headers,json={'status':'in_review','response':'Review started'})
        self.assertEqual(res.status_code,200,res.text)
    def test_close_preserves_financial_foreign_keys_and_revokes_access(self):
        conn=self.connect();cur=conn.cursor()
        cur.execute('INSERT INTO credit_wallets(user_id,balance) VALUES (%s,10) RETURNING id',(self.uid,));wid=cur.fetchone()[0]
        cur.execute("INSERT INTO credit_transactions(wallet_id,type,amount,balance_after) VALUES (%s,'BONUS',10,10)",(wid,))
        cur.execute("INSERT INTO payment_events(payment_id,wallet_id) VALUES ('synthetic-payment',%s)",(wid,))
        cur.execute("INSERT INTO api_keys(key,user_id) VALUES ('synthetic-secret',%s)",(self.uid,));conn.commit();conn.close()
        res=self.client.delete('/v1/privacy/account',headers=self.headers);self.assertEqual(res.status_code,200,res.text)
        self.assertEqual(self.client.get('/v1/privacy/export',headers=self.headers).status_code,401)
        conn=self.connect();cur=conn.cursor();cur.execute('SELECT is_active FROM api_keys WHERE user_id=%s',(self.uid,));self.assertEqual(cur.fetchone()[0],0)
        cur.execute('SELECT count(*) FROM payment_events');self.assertEqual(cur.fetchone()[0],1);conn.close()
    def test_retention_requires_approval_and_respects_holds(self):
        now=int(time.time());conn=self.connect();cur=conn.cursor()
        for uid in [self.uid,self.other]:
            cur.execute("INSERT INTO translation_history(user_id,source_lang,target_lang,created_at) VALUES (%s,'eng_Latn','hin_Deva',%s)",(uid,now-400*86400))
        self.assertEqual(run_retention(conn)['status'],'awaiting_policy_approval')
        cur.execute("INSERT INTO privacy_erasure_jobs(user_id,requested_at,updated_at,legal_hold) VALUES (%s,%s,%s,TRUE)",(self.uid,now,now))
        cur.execute("INSERT INTO privacy_retention_policy(usage_days,request_days,security_days,basis,approved_at) VALUES (365,365,365,'Synthetic test policy',%s)",(now,))
        result=run_retention(conn);self.assertEqual(result['deleted']['translation_history'],1)
        cur.execute('SELECT user_id FROM translation_history');self.assertEqual(cur.fetchone()[0],self.uid);conn.rollback();conn.close()
    def test_erasure_blocked_until_review_complete(self):
        conn=self.connect();cur=conn.cursor();close_account(cur,self.uid);conn.commit()
        cur.execute('SELECT id FROM privacy_erasure_jobs');jid=cur.fetchone()[0]
        with self.assertRaises(HTTPException):erase_eligible_account(cur,jid,self.admin)
        conn.rollback()
        cur.execute("UPDATE privacy_erasure_jobs SET eligible_at=%s,processors_confirmed=TRUE,backups_confirmed=TRUE,approved_by=%s,retention_basis='Synthetic evidence only' WHERE id=%s",(int(time.time())-1,self.admin,jid))
        result=erase_eligible_account(cur,jid,self.admin);self.assertEqual(result['status'],'completed')
        cur.execute('SELECT email,password_hash FROM users WHERE id=%s',(self.uid,));self.assertEqual(cur.fetchone(),(f'closed-{self.uid}@erased.invalid','!closed'))
        conn.rollback();conn.close()
    def test_correction_and_notice_do_not_reverse_withdrawal(self):
        res=self.client.patch('/v1/privacy/profile',headers=self.headers,json={'name':'Correct name'});self.assertEqual(res.status_code,200,res.text)
        self.client.post('/v1/privacy/requests',headers=self.headers,json={'kind':'withdrawal','details':'Stop processing'})
        res=self.client.post('/v1/privacy/acknowledge',headers=self.headers,json={'notice_version':'2026-10-16','acknowledged':True,'adult_confirmed':True});self.assertEqual(res.status_code,200,res.text)
        self.assertTrue(self.client.get('/v1/privacy/state',headers=self.headers).json()['processing_withdrawn'])
    def test_stale_notice_blocks_translation(self):
        conn=self.connect()
        with self.assertRaises(HTTPException):ensure_processing_allowed(conn,self.other)
        conn.close()

    def test_owned_org_blocks_closure_without_destroying_shared_data(self):
        conn=self.connect();cur=conn.cursor()
        cur.execute("INSERT INTO organizations(name,slug,owner_user_id) VALUES ('Test org','test-org',%s)",(self.uid,))
        conn.commit();conn.close()
        res=self.client.delete('/v1/privacy/account',headers=self.headers)
        self.assertEqual(res.status_code,409,res.text)
        self.assertEqual(self.client.get('/v1/privacy/export',headers=self.headers).status_code,200)
    def test_incident_drafts_require_evidence_before_closure(self):
        payload={'discovered_at':int(time.time()),'summary':'Synthetic drill, no actual breach','consequences':'Synthetic consequences','mitigation':'Synthetic containment','user_actions':'No action needed for drill','contact':'test@example.invalid'}
        self.assertEqual(self.client.post('/v1/admin/privacy/incidents',headers=self.headers,json=payload).status_code,403)
        res=self.client.post('/v1/admin/privacy/incidents',headers=self.admin_headers,json=payload)
        self.assertEqual(res.status_code,201,res.text);self.assertEqual(res.json()['delivery'],'not_sent')
        ident=res.json()['id']
        res=self.client.patch(f'/v1/admin/privacy/incidents/{ident}',headers=self.admin_headers,json={'board_initial_evidence':'','board_detailed_evidence':'','user_notification_evidence':'','status':'closed'})
        self.assertEqual(res.status_code,422,res.text)
    def test_adult_declaration_and_stale_notice_rejected(self):
        for payload in [{'notice_version':'stale','acknowledged':True,'adult_confirmed':True},{'notice_version':'2026-10-16','acknowledged':True,'adult_confirmed':False}]:
            self.assertEqual(self.client.post('/v1/privacy/acknowledge',headers=self.headers,json=payload).status_code,422)
    def test_retention_policy_rejects_short_periods(self):
        res=self.client.put('/v1/admin/privacy/retention-policy',headers=self.admin_headers,json={'usage_days':30,'request_days':365,'security_days':365,'basis':'Synthetic policy'})
        self.assertEqual(res.status_code,422)
    def test_admin_cannot_approve_premature_erasure(self):
        self.client.delete('/v1/privacy/account',headers=self.headers)
        conn=self.connect();cur=conn.cursor();cur.execute('SELECT id FROM privacy_erasure_jobs');ident=cur.fetchone()[0];conn.close()
        res=self.client.patch(f'/v1/admin/privacy/erasure-jobs/{ident}',headers=self.admin_headers,json={'eligible_at':int(time.time()),'retention_basis':'Synthetic review','legal_hold':False,'processors_confirmed':True,'backups_confirmed':True})
        self.assertEqual(res.status_code,422,res.text)

if __name__=='__main__':unittest.main()
