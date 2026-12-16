"""Local Docker acceptance check, using fictional fixtures and private credentials."""
from pathlib import Path
import getpass,json,subprocess,time,urllib.request,urllib.error,uuid,os,sys
ROOT=Path(__file__).resolve().parents[1]
COMPOSE=['docker','compose','-f','compose.fullstack.yaml']
def docker(*args):subprocess.run(COMPOSE+list(args),cwd=ROOT,check=True)
def request(path,body=None,token=None):
 data=None if body is None else json.dumps(body).encode();headers={'Content-Type':'application/json'}
 if token:headers['Authorization']='Bearer '+token
 req=urllib.request.Request('http://127.0.0.1:8000/api'+path,data=data,headers=headers)
 with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
def wait_for(fn,description,seconds=600):
 end=time.monotonic()+seconds
 while time.monotonic()<end:
  try:
   value=fn()
   if value:return value
  except (urllib.error.URLError,TimeoutError,ConnectionError):pass
  time.sleep(2)
 raise RuntimeError('Timed out waiting for '+description)
def main():
 subprocess.run(['docker','info'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
 if not (ROOT/'.env').exists():subprocess.run([sys.executable,str(ROOT/'scripts/configure_docker.py')],check=True)
 password=getpass.getpass('Application password selected during setup: ')
 docker('up','--build','-d');health=wait_for(lambda:request('/health'),'API readiness');assert health['schema_tables']==52
 def login(name):return request('/login',{'username':name,'password':password})['access_token']
 customer,reviewer,admin=[login(x) for x in ['customer','reviewer','admin']]
 plans=request('/products',token=customer);run=uuid.uuid4().hex
 q=request('/applications',{'plan_id':plans[0]['id'],'coverage':'100000','health':dict(BMI=26,Age=8,GenHlth=3,PhysActivity=1,Smoker=0,HighBP=0,HighChol=0,HeartDiseaseorAttack=0),'request_key':'docker-'+run,'fictional_data':True},customer);qid=q['quote_id']
 request(f'/quotes/{qid}/review',{'decision':'MODIFY','reason':'Fictional Docker acceptance test','amount':'95.00'},reviewer)
 request(f'/quotes/{qid}/accept',{},customer);issued=request(f'/quotes/{qid}/issue',{},reviewer);cid=issued['contract_id']
 again=request(f'/quotes/{qid}/issue',{},reviewer);assert again['contract_id']==cid
 saved=request(f'/quotes/{qid}',token=customer);assert float(saved['suggested_monthly'])==100 and float(saved['approved_monthly'])==95
 fixtures=json.loads((ROOT/'scripts/docker_smoke_fixtures.json').read_text());ids=[];training=None
 for i,item in enumerate(fixtures):
  result=request('/documents',{'key':f'docker-{run}-{i}','title':item['title'],'body':item['body']+' Fictional run '+run,'source_note':'Synthetic labeled software acceptance fixture; not patient data','fictional_or_public':True},admin);did=result['document_id'];ids.append(did)
  wait_for(lambda:request(f'/documents/{did}',token=admin)['processing_status']=='PROCESSED','worker classification')
  reviewed=request(f'/documents/{did}/review',{'decision':'APPROVED','topics':[],'label':item['label']},admin);training=reviewed.get('training_job_id') or training
 assert training is not None
 job=wait_for(lambda:next((j for j in request('/jobs',token=admin) if j['id']==training and j['state'] in ['SUCCEEDED','REJECTED','FAILED']),None),'training completion')
 assert job['state'] in ['SUCCEEDED','REJECTED'],job
 print('Fictional policy and worker training verified. Restarting containers without deleting volumes.')
 docker('down');docker('up','-d');wait_for(lambda:request('/health'),'restart readiness');customer=login('customer');admin=login('admin')
 after=request(f'/quotes/{qid}',token=customer);assert after['contract_id']==cid and float(after['approved_monthly'])==95
 assert request(f'/documents/{ids[0]}',token=admin)['processing_status']=='PROCESSED'
 result={'status':'PASS','environment':'User local Docker Engine','verified_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'schema_tables':52,'quote_id':qid,'contract_id_before':cid,'contract_id_after':after['contract_id'],'source_proposal':100,'reviewed_monthly':95,'document_ids':ids,'training_job':job,'checks':['API readiness','customer/reviewer/admin login','real quote transaction','review/accept/issue order','idempotent issuance','actual worker classification','actual text training and validation gate','container restart with volumes retained','quote/policy/document persistence'],'model_promotion':'Not performed automatically; human administrator controls publication'}
 out=ROOT/'runtime/docker_acceptance.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(result,indent=2));print('PASS. Evidence saved to runtime/docker_acceptance.json. Services remain running at http://127.0.0.1:8000.')
if __name__=='__main__':
 try:main()
 except (FileNotFoundError,subprocess.CalledProcessError):raise SystemExit('Docker is unavailable or a Docker command failed. Open Docker Desktop, wait until its engine is running, then retry. Existing volumes are retained.')
