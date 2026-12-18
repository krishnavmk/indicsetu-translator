"""Exercise privacy endpoints without loading inference models or touching user data."""
import unittest
from unittest.mock import patch
from typing import Optional
from fastapi import FastAPI, HTTPException, Header
from fastapi.testclient import TestClient
from privacy_controls import privacy_router, ensure_processing_allowed, NOTICE_VERSION, validate_public_privacy_configuration

class Cursor:
    def __init__(self):
        self.queries = []
        self.description = [(k,) for k in ['id','kind','details','status','response','created_at','updated_at','due_at']]
        self.row = (1,)
    def execute(self, sql, params=()): self.queries.append((sql, params))
    def fetchone(self): return self.row
    def fetchall(self): return [(7,'access','My records','open','',1,1,2)]

class Connection:
    def __init__(self):
        self.cur = Cursor(); self.committed = False; self.rolled_back = False; self.closed = False
    def cursor(self): return self.cur
    def commit(self): self.committed = True
    def rollback(self): self.rolled_back = True
    def close(self): self.closed = True

class PrivacyTests(unittest.TestCase):
    def setUp(self):
        self.conn = Connection()
        def user(authorization: Optional[str] = Header(None)):
            if authorization != 'Bearer user': raise HTTPException(401)
            return {'sub': '23'}
        def admin(authorization: Optional[str] = Header(None)):
            if authorization != 'Bearer admin': raise HTTPException(403)
            return {'sub': '99'}
        app = FastAPI(); app.include_router(privacy_router(lambda: self.conn, user, admin))
        self.client = TestClient(app); self.headers = {'Authorization':'Bearer user'}
    def test_unauthenticated_request_rejected(self):
        self.assertEqual(self.client.get('/v1/privacy/requests').status_code,401)
        self.assertEqual(self.conn.cur.queries, [])
    def test_list_is_scoped_to_authenticated_user(self):
        res = self.client.get('/v1/privacy/requests',headers=self.headers)
        self.assertEqual(res.status_code,200)
        self.assertEqual(self.conn.cur.queries[0][1], (23,))
        self.assertTrue(self.conn.closed)
    def test_withdrawal_and_request_commit_together(self):
        res = self.client.post('/v1/privacy/requests',headers=self.headers,json={'kind':'withdrawal','details':'Stop processing'})
        self.assertEqual(res.status_code,201)
        self.assertIn('processing_withdrawn = TRUE',self.conn.cur.queries[0][0])
        self.assertEqual(self.conn.cur.queries[0][1],(23,))
        self.assertTrue(self.conn.committed)
    def test_blank_and_unknown_requests_rejected(self):
        for body in [{'kind':'access','details':'  '},{'kind':'unknown','details':'test'}]:
            self.assertEqual(self.client.post('/v1/privacy/requests',headers=self.headers,json=body).status_code,422)
        self.assertFalse(self.conn.committed)
    def test_user_cannot_review_queue(self):
        self.assertEqual(self.client.get('/v1/admin/privacy/requests',headers=self.headers).status_code,403)
    def test_missing_request_rolls_back(self):
        self.conn.cur.row = None
        res=self.client.patch('/v1/admin/privacy/requests/999',headers={'Authorization':'Bearer admin'},json={'status':'completed','response':'Reviewed'})
        self.assertEqual(res.status_code,404); self.assertTrue(self.conn.rolled_back)
    def test_withdrawn_and_deleted_accounts_cannot_process(self):
        for row in [(True,),None]:
            self.conn.cur.row=row
            with self.assertRaises(HTTPException): ensure_processing_allowed(self.conn,user_id=23)
    def test_withdrawn_org_owner_cannot_process(self):
        self.conn.cur.row=(True,)
        with self.assertRaises(HTTPException): ensure_processing_allowed(self.conn,org_id=4)
    def test_active_account_can_process(self):
        responses=iter([(False,), (NOTICE_VERSION,), (True,)])
        self.conn.cur.fetchone=lambda: next(responses)
        ensure_processing_allowed(self.conn,user_id=23)

class ConfigurationTests(unittest.TestCase):
    def test_development_does_not_require_public_identity(self):
        with patch.dict('os.environ',{},clear=True):validate_public_privacy_configuration(False)
    def test_production_blocks_missing_identity(self):
        with patch.dict('os.environ',{},clear=True):
            with self.assertRaises(RuntimeError):validate_public_privacy_configuration(True)
    def test_production_blocks_wildcard_origin(self):
        with patch.dict('os.environ',{'PRIVACY_OPERATOR_NAME':'Synthetic Operator','PRIVACY_CONTACT_EMAIL':'test@example.invalid','ALLOWED_ORIGINS':'*'},clear=True):
            with self.assertRaises(RuntimeError):validate_public_privacy_configuration(True)
    def test_production_accepts_explicit_configuration(self):
        with patch.dict('os.environ',{'PRIVACY_OPERATOR_NAME':'Synthetic Operator','PRIVACY_CONTACT_EMAIL':'test@example.invalid','ALLOWED_ORIGINS':'https://test.example.invalid'},clear=True):
            validate_public_privacy_configuration(True)

if __name__ == '__main__': unittest.main()
