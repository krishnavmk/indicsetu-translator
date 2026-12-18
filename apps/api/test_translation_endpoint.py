"""Execute actual endpoint function with fake inference/DB; no model imports."""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

class HTTPError(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code

class Connection:
    def __init__(self):
        self.committed = False
    def cursor(self): return self
    def execute(self, *args): pass
    def fetchone(self): return (7,)
    def commit(self): self.committed = True
    def close(self): pass

class EndpointTests(unittest.TestCase):
    def setup_endpoint(self, balance=100, failure=False):
        connection = Connection()
        charges = []
        def translate(**kwargs):
            if failure: raise HTTPError(503, 'unavailable')
            return dict(translated_text='नमस्ते', input_chars=len(kwargs['text']), output_chars=6,
                        processing_ms=1, model='fake', warnings=[], detected_languages=['eng_Latn'])
        namespace = dict(Depends=lambda _: None, get_translation_principal=lambda: None,
                         V1TranslateRequest=object, get_db_connection=lambda:connection,
                         enforce_api_key_rate_limit=lambda *_:None,
                         _get_or_create_wallet=lambda *_, **__:dict(id=1,balance=balance),
                         CREDITS_PER_CHAR=1, translation_service=SimpleNamespace(translate=translate),
                         _deduct_credits=lambda _, wid, amount, **kw: charges.append(amount) or balance-amount,
                         HTTPException=HTTPError, time=SimpleNamespace(time=lambda:0))
        tree = ast.parse(Path(__file__).with_name('backend_server.py').read_text())
        function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name=='v1_translate')
        function.decorator_list=[]
        exec(compile(ast.Module(body=[function],type_ignores=[]), '<endpoint>', 'exec'),namespace)
        self.connection,self.charges=connection,charges
        return namespace['v1_translate']

    def request(self):
        return SimpleNamespace(text='Hello.',source_lang='auto',target_lang='hin_Deva',preserve_entities=[],
                               preserve_technical_terms=True,mixed_language_support=True)

    def test_response_and_original_character_charge(self):
        endpoint=self.setup_endpoint()
        response=endpoint(self.request(),dict(user_id=1,org_id=None,api_key=None))
        self.assertEqual(self.charges,[6])
        self.assertEqual(response['credits_charged'],6)
        self.assertEqual(response['wallet_balance'],94)
        self.assertTrue(self.connection.committed)
        for key in ['translated_text','source_lang','target_lang','history_id','processing_ms','model']:
            self.assertIn(key,response)

    def test_insufficient_balance_no_charge(self):
        endpoint=self.setup_endpoint(balance=0)
        with self.assertRaises(HTTPError) as error:
            endpoint(self.request(),dict(user_id=1,org_id=None,api_key=None))
        self.assertEqual(error.exception.status_code,402)
        self.assertEqual(self.charges,[])

    def test_inference_error_no_charge(self):
        endpoint=self.setup_endpoint(failure=True)
        with self.assertRaises(HTTPError):
            endpoint(self.request(),dict(user_id=1,org_id=None,api_key=None))
        self.assertEqual(self.charges,[])
        self.assertFalse(self.connection.committed)

    def test_api_key_principal(self):
        endpoint=self.setup_endpoint()
        self.assertEqual(endpoint(self.request(),dict(user_id=1,org_id=None,api_key='fake'))['credits_charged'],6)
