import os, tempfile, unittest
from pathlib import Path

class ApiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory()
  os.environ['BIRI_DB_PATH']=str(Path(cls.tmp.name)/'test.db')
  from server import app
  cls.app=app
 @classmethod
 def tearDownClass(cls): cls.tmp.cleanup()
 def setUp(self): self.client=self.app.test_client()
 def test_health(self):
  self.assertEqual(self.client.get('/health/live').status_code,200)
  self.assertEqual(self.client.get('/health/ready').status_code,200)
 def test_catalog(self): self.assertEqual(self.client.get('/api/catalog').status_code,200)
 def test_invalid_json(self): self.assertEqual(self.client.post('/api/login',json=[1]).status_code,400)
 def test_non_json(self): self.assertEqual(self.client.post('/api/login',data='x').status_code,415)
 def test_cross_site(self): self.assertEqual(self.client.post('/api/login',json={},headers={'Sec-Fetch-Site':'cross-site'}).status_code,403)
 def test_admin_denied(self): self.assertIn(self.client.post('/api/v18/finance',json={}).status_code,(401,403))
 def test_private_cache(self): self.assertEqual(self.client.get('/api/me').headers['Cache-Control'],'no-store')
 def test_registration(self):
  r=self.client.post('/api/register',json=dict(name='Test',email='test@example.com',password='test-password-123',role='customer'))
  self.assertEqual(r.status_code,200)
  self.assertEqual(self.client.get('/api/me').json['role'],'customer')
  self.assertEqual(self.client.post('/api/admin_data',json={}).status_code,403)
  self.assertEqual(self.client.post('/api/logout',json={}).status_code,200)
  self.assertIsNone(self.client.get('/api/me').json)
 def test_security_headers(self):
  r=self.client.get('/')
  self.assertEqual(r.headers['X-Frame-Options'],'DENY')
  self.assertEqual(r.headers['X-Content-Type-Options'],'nosniff')
 def test_oversized_registration(self):
  r=self.client.post('/api/register',json=dict(name='x'*121,email='long@example.com',password='test-password-123',role='customer'))
  self.assertEqual(r.status_code,400)
 def test_oversized_login(self):
  self.assertEqual(self.client.post('/api/login',json=dict(email='test@example.com',password='x'*257)).status_code,401)
