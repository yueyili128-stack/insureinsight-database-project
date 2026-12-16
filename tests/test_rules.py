"""Run the same workflow boundary cases as JavaScript against actual PostgreSQL."""
import json,unittest,uuid
from pathlib import Path
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from insureinsight.db import Database
from insureinsight.security import Auth
from insureinsight.service import Workflow
from test_workflows import BASE
class SharedRuleTests(unittest.TestCase):
 def test_shared_workflow_cases(self):
  import os
  db=Database();auth=Auth(db);flow=Workflow(db);actors={role:auth.login(name,os.environ['DEMO_PASSWORD']) for role,name in [('CUSTOMER','customer'),('REVIEWER','reviewer'),('ADMIN','admin')]}
  clock=datetime(2026,12,16,12,tzinfo=timezone.utc)
  cases=json.loads((Path(__file__).parent/'workflow_cases.json').read_text())
  try:
   for case in cases:
    with self.subTest(case=case['name']):
     with patch('insureinsight.service.now',return_value=clock):qid=flow.submit(actors['CUSTOMER'],1,100000,BASE,str(uuid.uuid4()))
     seen_policy=None;seen_acceptance=None
     for step in case['steps']:
      def operation():
       actor=actors[step['role']];value=step.get('value',{})
       if step['action']=='review':return flow.review(actor,qid,value['decision'],value['reason'],value.get('amount'))
       return getattr(flow,step['action'])(actor,qid)
      with patch('insureinsight.service.now',return_value=clock+timedelta(days=step.get('days',0))):
       if step.get('error'):
        with self.assertRaises((ValueError,PermissionError)):operation()
       else:
        result=operation()
        if step['action']=='issue':
         if seen_policy is not None:self.assertEqual(result,seen_policy)
         seen_policy=result
        if step['action']=='accept':
         if seen_acceptance is not None:self.assertEqual(result,seen_acceptance)
         seen_acceptance=result
     with db.session() as s:self.assertEqual(float(s.get(db.table('Quote'),qid).suggested_premium),100)
  finally:db.engine.dispose()
