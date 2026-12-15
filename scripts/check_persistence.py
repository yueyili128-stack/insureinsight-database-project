"""Verify persistence across actual native PostgreSQL and API restarts on Linux/WSL."""
from pathlib import Path
import os,sys,tempfile,json,uuid
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r));os.environ['INSUREINSIGHT_RUNTIME']=tempfile.mkdtemp(prefix='insure-persistence-');os.environ['DEMO_PASSWORD']='Synthetic-only-test-password-2026'
from insureinsight.localdb import local_postgres
from insureinsight.bootstrap import initialize
from insureinsight.api import create_app
from fastapi.testclient import TestClient
with local_postgres(55438) as url:
 os.environ['DATABASE_URL']=url;db=initialize(url)
 with TestClient(create_app(db)) as c:
  token=c.post('/api/login',json={'username':'admin','password':os.environ['DEMO_PASSWORD']}).json()['access_token'];h={'Authorization':'Bearer '+token};before=c.post('/api/demo/workflow',headers=h,json={'request_key':str(uuid.uuid4())});assert before.status_code==200,before.text;before=before.json();before['quote_id']=before['quote']['quote_id']
 db.engine.dispose()
with local_postgres(55438) as url:
 os.environ['DATABASE_URL']=url;db=initialize(url)
 with TestClient(create_app(db)) as c:
  token=c.post('/api/login',json={'username':'admin','password':os.environ['DEMO_PASSWORD']}).json()['access_token'];h={'Authorization':'Bearer '+token};after=c.get('/api/quotes/'+str(before['quote_id']),headers=h);assert after.status_code==200,after.text;after=after.json();assert after['contract_id']==before['contract_id']
 db.engine.dispose()
(r/'docs/Persistence_Evidence.json').write_text(json.dumps({'status':'PASS','method':'Created a fictional case through the API; stopped PostgreSQL and disposed the API database engine; restarted both against the same persisted data directory; authenticated with a new session and re-read the quote.','quote_id':before['quote_id'],'contract_id_before':before['contract_id'],'contract_id_after':after['contract_id'],'same_policy_after_database_restart':True,'boundary':'Actual native PostgreSQL restart verified; Docker Engine is not installed in the execution environment, so no Docker execution claim is made.'},indent=2))
print('Persistence restart verification passed')
