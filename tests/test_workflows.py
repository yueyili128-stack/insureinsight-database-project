"""Integration tests against the actual inherited PostgreSQL schema."""
import unittest,uuid,threading,time,json
from unittest.mock import patch
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import select,func,event
from insureinsight.config import PRIOR
from insureinsight.security import Auth,AccessDenied
from insureinsight.service import Workflow
from insureinsight.pipeline import Documents,Worker,training_corpus
BASE=dict(BMI=26,PhysActivity=1,Smoker=0,Age=8,HighBP=0,HighChol=0,HeartDiseaseorAttack=0,GenHlth=3)
TRAIN_FIXTURES=[
 ('Cancer treatment research',1,'Synthetic annotated abstract on neoplasms. Tumor oncology chemotherapy cancer treatment response and malignant cells are described for this classroom workflow.'),
 ('Tumor response research',1,'Synthetic labeled medical abstract. A malignant tumor and neoplasms were studied with oncology treatment and chemotherapy response for software testing.'),
 ('Digestive disorders research',2,'Synthetic labeled abstract. Digestive system diseases involving intestinal inflammation bowel disease stomach symptoms and gastrointestinal treatment are studied.'),
 ('Intestinal treatment research',2,'Synthetic labeled abstract describing gastrointestinal and digestive system diseases. Bowel inflammation intestinal symptoms and stomach disorders are discussed.'),
 ('Nervous system research',3,'Synthetic labeled abstract on nervous system diseases. Brain neurons neurological disease and spinal cord function are discussed in this software fixture.')]
class WorkflowTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  from insureinsight.db import Database
  cls.db=Database();cls.auth=Auth(cls.db);cls.flow=Workflow(cls.db);cls.docs=Documents(cls.db);cls.worker=Worker(cls.db)
  import os
  password=os.environ['DEMO_PASSWORD'];cls.customer=cls.auth.login('customer',password);cls.other=cls.auth.login('customer2',password);cls.reviewer=cls.auth.login('reviewer',password);cls.admin=cls.auth.login('admin',password)
 @classmethod
 def tearDownClass(cls):cls.db.engine.dispose()
 def quote(self):return self.flow.submit(self.customer,1,100000,BASE,str(uuid.uuid4()))
 def drain(self):
  for _ in range(100):
   if self.worker.run_one() is None:break
 def count(self,table):
  with self.db.session() as s:return s.scalar(select(func.count()).select_from(self.db.table(table)))
 def test_01_valid_application(self):
  qid=self.quote();row=next(x for x in self.flow.list_quotes(self.customer) if x['quote_id']==qid);self.assertEqual(row['suggested_monthly'],Decimal('100.00'));self.assertIsNone(row['decision'])
 def test_02_missing_unknown_input(self):
  before=self.count('InsuranceApplication');values=dict(BASE,HighBP=None)
  with self.assertRaises(ValueError):self.flow.submit(self.customer,1,100000,values,str(uuid.uuid4()))
  self.assertEqual(before,self.count('InsuranceApplication'))
 def test_03_invalid_bmi_and_coverage(self):
  for bmi,coverage in [(float('nan'),100000),(90,100000),(26,-1)]:
   with self.assertRaises(ValueError):self.flow.submit(self.customer,1,coverage,dict(BASE,BMI=bmi),str(uuid.uuid4()))
 def test_04_idempotent_submission(self):
  key=str(uuid.uuid4());a=self.flow.submit(self.customer,1,100000,BASE,key);b=self.flow.submit(self.customer,1,100000,BASE,key);self.assertEqual(a,b)
 def test_05_customer_cannot_review(self):
  with self.assertRaises(AccessDenied):self.flow.review(self.customer,self.quote(),'APPROVE','Not authorized')
 def test_06_ownership(self):
  qid=self.quote()
  self.assertNotIn(qid,[x['quote_id'] for x in self.flow.list_quotes(self.other)])
  with self.assertRaises(AccessDenied):self.flow.accept(self.other,qid)
 def test_07_unreviewed_cannot_accept_or_issue(self):
  qid=self.quote()
  with self.assertRaises(ValueError):self.flow.accept(self.customer,qid)
  with self.assertRaises(ValueError):self.flow.issue(self.reviewer,qid)
 def test_08_reject_preserved(self):
  qid=self.quote();self.flow.review(self.reviewer,qid,'REJECT','Insufficient demonstration information')
  with self.assertRaises(ValueError):self.flow.accept(self.customer,qid)
 def test_09_modified_accepted_issued(self):
  qid=self.quote();self.flow.review(self.reviewer,qid,'MODIFY','Illustrative manual adjustment',95);self.flow.accept(self.customer,qid);cid=self.flow.issue(self.reviewer,qid);row=next(x for x in self.flow.policies(self.customer) if x['id']==cid);self.assertEqual(row['monthly_premium'],95)
  with self.db.session() as s:self.assertEqual(s.get(self.db.table('Quote'),qid).suggested_premium,100)
 def test_10_duplicate_review_rejected(self):
  qid=self.quote();self.flow.review(self.reviewer,qid,'APPROVE','Accepted demonstration')
  with self.assertRaises(ValueError):self.flow.review(self.reviewer,qid,'APPROVE','Repeat')
 def test_11_issue_is_idempotent(self):
  qid=self.quote();self.flow.review(self.reviewer,qid,'APPROVE','Approved');self.flow.accept(self.customer,qid);a=self.flow.issue(self.reviewer,qid);b=self.flow.issue(self.reviewer,qid);self.assertEqual(a,b)
 def test_12_atomic_rollback(self):
  qid=self.quote();self.flow.review(self.reviewer,qid,'APPROVE','Approved');self.flow.accept(self.customer,qid);before={name:self.count(name) for name in ['Contract','ContractBenefit','ContractParty','ContractPremium','ApplicationEvent']}
  with patch.object(self.flow,'_premium',side_effect=RuntimeError('Injected failure after benefit creation')):
   with self.assertRaises(RuntimeError):self.flow.issue(self.reviewer,qid)
  self.assertEqual(before,{name:self.count(name) for name in before})
 def test_13_concurrent_issue(self):
  qid=self.quote();self.flow.review(self.reviewer,qid,'APPROVE','Approved');self.flow.accept(self.customer,qid)
  with ThreadPoolExecutor(max_workers=2) as pool:ids=list(pool.map(lambda _:self.flow.issue(self.reviewer,qid),range(2)))
  self.assertEqual(ids[0],ids[1])
 def test_14_single_quote_list_query(self):
  statements=[]
  def capture(conn,cursor,statement,parameters,context,executemany):
   if statement.lstrip().upper().startswith('SELECT'):statements.append(statement)
  event.listen(self.db.engine,'before_cursor_execute',capture)
  try:self.flow.list_quotes(self.customer)
  finally:event.remove(self.db.engine,'before_cursor_execute',capture)
  self.assertEqual(len(statements),2) # one principal lookup plus one explicit joined list query
 def test_15_document_duplicate_and_new_version(self):
  key='test-'+str(uuid.uuid4());body='Public educational diabetes prevention and exercise document for software testing.';a,created=self.docs.ingest(self.admin,key,'Test document',body,'Synthetic software fixture');b,duplicate=self.docs.ingest(self.admin,key,'Test document',body,'Synthetic software fixture');c,new=self.docs.ingest(self.admin,key,'Test document',body+' Updated content.','Synthetic software fixture');self.assertTrue(created);self.assertFalse(duplicate);self.assertEqual(a,b);self.assertNotEqual(a,c);self.drain()
  row=next(x for x in self.docs.list(self.admin) if x['id']==c);self.assertEqual(row['processing_status'],'PROCESSED');self.assertIsNotNone(row['model_version_id'])
 def test_16_document_permissions(self):
  with self.assertRaises(AccessDenied):self.docs.ingest(self.customer,'bad','Private','Some public example text with adequate length.','Synthetic')
 def test_17_corrupt_document_isolated(self):
  from insureinsight.config import RUNTIME
  did,_=self.docs.ingest(self.admin,'corrupt-'+str(uuid.uuid4()),'Corrupt fixture','Synthetic educational smoking cessation example for integrity testing.','Synthetic fixture')
  with self.db.session() as s:d=s.get(self.db.table('DocumentVersion'),did);obj=s.get(self.db.table('LakeObject'),d.object_id);path=RUNTIME/obj.object_key
  original=path.read_bytes();path.write_text('tampered');self.drain();path.write_bytes(original);row=next(x for x in self.docs.list(self.admin) if x['id']==did);self.assertEqual(row['processing_status'],'FAILED')
 def test_18_approved_search_only(self):
  key='search-'+str(uuid.uuid4());did,_=self.docs.ingest(self.admin,key,'Unique quasar exercise resource','A synthetic quasar exercise document about diabetes prevention and physical activity.','Synthetic searchable fixture');self.drain();self.assertFalse(any(x['document_id']==did for x in self.docs.search(self.customer,'quasar exercise')));self.docs.review(self.reviewer,did,'APPROVED',['physical_activity'],None);self.assertTrue(any(x['document_id']==did for x in self.docs.search(self.customer,'quasar exercise')))
 def test_19_no_auto_label_training(self):
  with self.assertRaises(ValueError):self.docs.request_training(self.admin)
 def test_20_automatic_retrain_gate_and_deploy(self):
  ids=[]
  for index,(title,label,body) in enumerate(TRAIN_FIXTURES):
   did,_=self.docs.ingest(self.admin,f'training-{index}',title,body,'Synthetic annotated integration fixture; not independently labeled clinical data');ids.append(did)
  self.drain();jobs=[]
  for did,(_,label,_) in zip(ids,TRAIN_FIXTURES):jobs.append(self.docs.review(self.reviewer,did,'APPROVED',[],label))
  self.assertIsNotNone(jobs[-1]);self.drain();job=next(j for j in self.docs.jobs(self.admin) if j['id']==jobs[-1]);self.assertEqual(job['state'],'SUCCEEDED');candidate=job['result']['model_id']
  with self.assertRaises(AccessDenied):self.docs.deploy(self.reviewer,candidate)
  self.docs.deploy(self.admin,candidate)
  with self.db.session() as s:self.assertEqual(s.get(self.db.table('ModelDeployment'),'text').model_version_id,candidate)
  self.docs.deploy(self.admin,101)
  with self.db.session() as s:self.assertEqual(s.get(self.db.table('ModelDeployment'),'text').model_version_id,101)
 def test_21_failed_training_preserves_active(self):
  T=self.db.table
  with self.db.session.begin() as s:
   deployment=s.get(T('ModelDeployment'),'text');before=deployment.model_version_id;job=T('PipelineJob')(job_type='TRAIN',requested_by=self.admin,state='QUEUED',payload={'document_ids':[-1],'baseline_model_id':before,'dataset_digest':'deliberate-invalid-test'},result={});s.add(job);s.flush();jid=job.id
  self.drain();row=next(j for j in self.docs.jobs(self.admin) if j['id']==jid);self.assertEqual(row['state'],'FAILED')
  with self.db.session() as s:self.assertEqual(s.get(T('ModelDeployment'),'text').model_version_id,before)
 def test_22_protected_split(self):
  train,val,protected=training_corpus();self.assertFalse(set(train.key)&set(val.key));self.assertTrue(set(val.key)<=protected);self.assertEqual(len(val),1498)
 def test_23_invalid_login(self):
  with self.assertRaises(AccessDenied):self.auth.login('admin','wrong password')
