"""HTTP + actual PostgreSQL integration, using the existing schema and worker."""
import os,unittest,uuid,json
from fastapi.testclient import TestClient
from insureinsight.api import create_app
from insureinsight.db import Database
from insureinsight.pipeline import Worker
class APITests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.db=Database();cls.app=create_app(cls.db);cls.client=TestClient(cls.app);cls.headers={}
  for name in ['customer','customer2','reviewer','admin']:
   r=cls.client.post('/api/login',json={'username':name,'password':os.environ['DEMO_PASSWORD']});assert r.status_code==200,r.text;cls.headers[name]={'Authorization':'Bearer '+r.json()['access_token']}
 @classmethod
 def tearDownClass(cls):cls.client.close();cls.db.engine.dispose()
 def request(self,method,path,who='customer',**kwargs):return self.client.request(method,'/api'+path,headers=self.headers[who],**kwargs)
 def quote(self):
  return self.request('POST','/applications',json={'health':dict(BMI=26,Age=8,GenHlth=3,PhysActivity=1,Smoker=0,HighBP=0,HighChol=0,HeartDiseaseorAttack=0),'coverage':'100000','plan_id':1,'request_key':str(uuid.uuid4()),'fictional_data':True})
 def test_a01_requires_authentication(self):self.assertEqual(self.client.get('/api/quotes').status_code,401)
 def test_a02_bad_login(self):self.assertEqual(self.client.post('/api/login',json={'username':'admin','password':'wrong'}).status_code,401)
 def test_a03_exact_cors(self):
  r=self.client.options('/api/quotes',headers={'Origin':'https://untrusted.example','Access-Control-Request-Method':'GET'});self.assertNotIn('access-control-allow-origin',r.headers)
  r=self.client.options('/api/quotes',headers={'Origin':'https://yueyili128-stack.github.io','Access-Control-Request-Method':'GET'});self.assertEqual(r.headers.get('access-control-allow-origin'),'https://yueyili128-stack.github.io')
 def test_a04_assessment_is_persisted(self):
  r=self.quote();self.assertEqual(r.status_code,200,r.text);q=r.json();self.assertEqual(float(q['suggested_monthly']),100);self.assertEqual(q['model'],'p3-health-v2');self.assertEqual(self.request('GET','/quotes/'+str(q['quote_id'])).json()['inputs']['BMI'],26)
 def test_a05_roles_not_client_selected(self):
  q=self.quote().json()['quote_id'];r=self.request('POST',f'/quotes/{q}/review',json={'decision':'APPROVE','reason':'Unauthorized'});self.assertEqual(r.status_code,403)
 def test_a06_ownership_on_detail_and_export(self):
  q=self.quote().json()['quote_id']
  for suffix in ['', '/download?format=pdf']:self.assertEqual(self.request('GET',f'/quotes/{q}'+suffix,'customer2').status_code,403)
 def test_a07_review_accept_issue_download(self):
  q=self.quote().json()['quote_id'];r=self.request('POST',f'/quotes/{q}/review','reviewer',json={'decision':'MODIFY','reason':'Synthetic API test adjustment','amount':'95.00'});self.assertEqual(r.status_code,200,r.text)
  self.assertEqual(self.request('POST',f'/quotes/{q}/accept').status_code,200);r=self.request('POST',f'/quotes/{q}/issue','reviewer');self.assertEqual(r.status_code,200,r.text);self.assertIsNotNone(r.json()['contract_id'])
  data=self.request('GET',f'/quotes/{q}/download').json();self.assertEqual(float(data['approved_monthly']),95);self.assertEqual(float(data['suggested_monthly']),100)
  pdf=self.request('GET',f'/quotes/{q}/download?format=pdf');self.assertTrue(pdf.content.startswith(b'%PDF'))
 def test_a08_new_client_sees_saved_data(self):
  q=self.quote().json()['quote_id']
  with TestClient(self.app) as other:self.assertEqual(other.get('/api/quotes/'+str(q),headers=self.headers['customer']).json()['quote_id'],q)
 def test_a09_actual_text_worker_and_retrieval(self):
  body='Synthetic API fixture about diabetes prevention and physical activity exercise, token '+str(uuid.uuid4())
  r=self.request('POST','/documents','admin',json={'key':'api-'+str(uuid.uuid4()),'title':'API exercise reference','body':body,'source_note':'Synthetic test text https://example.org/education','fictional_or_public':True});self.assertEqual(r.status_code,200,r.text);did=r.json()['document_id']
  self.assertEqual(self.request('GET',f'/documents/{did}').status_code,403)
  for _ in range(30):
   Worker(self.db).run_one()
   if self.request('GET',f'/documents/{did}','admin').json()['processing_status']=='PROCESSED':break
  r=self.request('POST',f'/documents/{did}/review','reviewer',json={'decision':'APPROVED','topics':['physical_activity'],'label':None});self.assertEqual(r.status_code,200,r.text)
  d=self.request('GET',f'/documents/{did}').json();self.assertEqual(d['body'],body);self.assertEqual(d['source_urls'],['https://example.org/education']);self.assertTrue(any(x['document_id']==did for x in self.request('GET','/search?q=exercise').json()))
 def test_a10_deploy_denied_to_reviewer(self):self.assertEqual(self.request('POST','/models/deploy','reviewer',json={'model_id':101}).status_code,403)
 def test_a11_admin_demo_is_idempotent_and_audited(self):
  key=str(uuid.uuid4());a=self.request('POST','/demo/workflow','admin',json={'request_key':key});b=self.request('POST','/demo/workflow','admin',json={'request_key':key});self.assertEqual(a.status_code,200,a.text);self.assertEqual(a.json()['contract_id'],b.json()['contract_id']);self.assertTrue(any(x['action']=='DEMO_ORCHESTRATION' for x in self.request('GET','/audit','admin').json()))
 def test_a12_logout_revokes_session(self):
  r=self.client.post('/api/login',json={'username':'customer2','password':os.environ['DEMO_PASSWORD']});h={'Authorization':'Bearer '+r.json()['access_token']};self.client.post('/api/logout',headers=h);self.assertEqual(self.client.get('/api/me',headers=h).status_code,401)
 def test_a13_schema_is_unchanged(self):self.assertEqual(self.client.get('/api/health').json()['schema_tables'],52)
 def test_a14_unknown_input_rejected(self):
  r=self.request('POST','/applications',json={'health':dict(BMI=26,Age=8,GenHlth=3,PhysActivity=1,Smoker=0,HighBP=None,HighChol=0,HeartDiseaseorAttack=0),'coverage':'100000','request_key':str(uuid.uuid4()),'fictional_data':True});self.assertEqual(r.status_code,422)
 def test_a15_document_global_hash_deduplication(self):
  body='Unique synthetic global document duplicate test '+str(uuid.uuid4());data={'title':'Deduplication fixture','body':body,'source_note':'Synthetic fixture','fictional_or_public':True}
  a=self.request('POST','/documents','admin',json=dict(data,key='first-'+str(uuid.uuid4())));b=self.request('POST','/documents','admin',json=dict(data,key='second-'+str(uuid.uuid4())));self.assertEqual(a.status_code,200,a.text);self.assertEqual(b.status_code,200,b.text);self.assertEqual(a.json()['document_id'],b.json()['document_id']);self.assertFalse(b.json()['created'])
