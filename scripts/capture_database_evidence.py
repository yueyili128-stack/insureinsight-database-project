"""Reproduce a fictional workflow and export actual PostgreSQL join results.
Run: python scripts/capture_database_evidence.py
Uses an isolated, temporary native PostgreSQL; never queries the user's Docker DB.
"""
from pathlib import Path
import os,sys,tempfile,json,uuid,hashlib
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ['INSUREINSIGHT_RUNTIME']=tempfile.mkdtemp(prefix='insure-report-db-')
os.environ['DEMO_PASSWORD']=uuid.uuid4().hex
from insureinsight.localdb import local_postgres
from insureinsight.bootstrap import initialize
from insureinsight.security import Auth
from insureinsight.service import Workflow
from sqlalchemy import text
SQL='''SELECT c.id AS customer_id, a.id AS application_id,
       h.id AS assessment_id, q.id AS quote_id,
       k.id AS contract_id, h.probability AS health_score,
       a.coverage_amount AS coverage_usd,
       q.suggested_premium AS original_monthly_usd,
       r.approved_premium AS reviewed_monthly_usd,
       p.annualized_premium AS annual_premium_usd,
       k.status AS policy_status
FROM insureinsight."Quote" q
JOIN insureinsight."InsuranceApplication" a ON a.id=q.application_id
JOIN insureinsight."Customer" c ON c.id=a.customer_id
JOIN insureinsight."HealthAssessment" h ON h.id=q.assessment_id
JOIN insureinsight."QuoteReview" r ON r.quote_id=q.id
JOIN insureinsight."ApplicationEvent" e
  ON e.quote_id=q.id AND e.event_type='ISSUED'
JOIN insureinsight."Contract" k ON k.id=e.contract_id
JOIN insureinsight."ContractBenefit" b ON b.contract_id=k.id
JOIN insureinsight."ContractPremium" p ON p.benefit_id=b.id
WHERE q.id=:quote_id;'''
request_key='report-evidence-'+str(uuid.uuid4())
values=dict(BMI=26,PhysActivity=1,Smoker=0,Age=8,HighBP=0,HighChol=0,HeartDiseaseorAttack=0,GenHlth=3)
with local_postgres(55439) as url:
 db=initialize(url);auth=Auth(db);flow=Workflow(db)
 customer=auth.login('customer',os.environ['DEMO_PASSWORD']);reviewer=auth.login('reviewer',os.environ['DEMO_PASSWORD'])
 with db.engine.connect() as c:before=c.scalar(text('SELECT count(*) FROM insureinsight."AuditEvent" WHERE details->>\'request_key\'=:key'),{'key':request_key})
 quote_id=flow.submit(customer,1,100000,values,request_key)
 flow.review(reviewer,quote_id,'MODIFY','Fictional report verification; manual adjustment, not a model discount.',95)
 flow.accept(customer,quote_id);contract_id=flow.issue(reviewer,quote_id)
 with db.engine.connect() as c:
  row=dict(c.execute(text(SQL),{'quote_id':quote_id}).mappings().one())
  events=[dict(r) for r in c.execute(text('SELECT event_type, contract_id FROM insureinsight."ApplicationEvent" WHERE quote_id=:q ORDER BY id'),{'q':quote_id}).mappings()]
 assert before==0 and int(row['contract_id'])==contract_id and float(row['original_monthly_usd'])==100 and float(row['reviewed_monthly_usd'])==95 and float(row['annual_premium_usd'])==1140
 db.engine.dispose()
 evidence={'status':'PASS','verified_at':datetime.now(timezone.utc).isoformat(),'environment':'Isolated native PostgreSQL; actual business-service transactions and SQL query, not browser simulation or user Docker','before_matching_submit_events':before,'after_joined_rows':1,'request_key':request_key,'input':values,'query_parameters':{'quote_id':quote_id},'query_sha256':hashlib.sha256(SQL.encode()).hexdigest(),'result':row,'application_events':events,'scope':'Fresh service-level rerun. The separate docker_acceptance.json records owner-run Docker persistence.'}
 (ROOT/'docs/Database_Write_Evidence.json').write_text(json.dumps(evidence,indent=2,default=str))
 (ROOT/'docs/Database_Write_Query.sql').write_text('-- Bind :quote_id to the generated quote ID from Database_Write_Evidence.json.\n'+SQL+'\n')
 lines=['ACTUAL POSTGRESQL QUERY RESULT','Environment: isolated native PostgreSQL','Method: business-service writes, then joined SQL read','',f'Before: matching submission audit events = {before}','After: 1 joined customer-to-policy row','']+[f'{k:25} {v}' for k,v in row.items()]+['','Events: '+', '.join(e['event_type'] for e in events),'','PASS: original 100; reviewed 95; annual 1140.','Independent from owner-run Docker contract 21.']
 (ROOT/'docs/Database_Write_Output.txt').write_text('\n'.join(lines)+'\n')
 print(json.dumps(evidence,indent=2,default=str))
