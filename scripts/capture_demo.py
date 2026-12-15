"""Run the actual Streamlit UI and record synthetic end-to-end screenshots."""
from pathlib import Path
import sys,os,tempfile,threading,subprocess,time,json,urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['INSUREINSIGHT_RUNTIME']=tempfile.mkdtemp(prefix='insureinsight-ui-')
os.environ['DEMO_PASSWORD']='Temporary-UI-test-password-2026'
from insureinsight.config import ROOT
from insureinsight.localdb import local_postgres
from playwright.sync_api import sync_playwright
OUT=ROOT/'docs/screenshots';OUT.mkdir(parents=True,exist_ok=True)
with local_postgres(55437) as url:
 os.environ['DATABASE_URL']=url
 from insureinsight.bootstrap import initialize
 from insureinsight.security import Auth
 from insureinsight.service import Workflow
 from insureinsight.pipeline import Documents
 from insureinsight.worker import loop
 db=initialize(url);auth=Auth(db);flow=Workflow(db);docs=Documents(db);admin=auth.login('admin',os.environ['DEMO_PASSWORD']);customer=auth.login('customer',os.environ['DEMO_PASSWORD']);stop=threading.Event();worker=threading.Thread(target=loop,args=(db,stop),daemon=True);worker.start()
 log=(Path(os.environ['INSUREINSIGHT_RUNTIME'])/'streamlit.log').open('w');app=subprocess.Popen([sys.executable,'-m','streamlit','run',str(ROOT/'app.py'),'--server.address','127.0.0.1','--server.port','8502','--server.headless','true','--browser.gatherUsageStats','false'],stdout=log,stderr=log,env=os.environ.copy())
 try:
  for _ in range(100):
   try:
    urllib.request.urlopen('http://127.0.0.1:8502/_stcore/health',timeout=1);break
   except Exception:time.sleep(.1)
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),headless=True,args=['--no-sandbox','--no-zygote','--single-process','--disable-gpu']);page=browser.new_page(viewport={'width':1440,'height':1050},device_scale_factor=1)
   page.goto('http://127.0.0.1:8502');page.get_by_role('button',name='Sign in',exact=True).wait_for(timeout=30000)
   def login(name):
    page.get_by_label('Username',exact=True).fill(name);page.get_by_label('Password',exact=True).fill(os.environ['DEMO_PASSWORD']);page.get_by_role('button',name='Sign in',exact=True).click();page.get_by_role('button',name='Sign out',exact=True).wait_for(timeout=15000)
   def logout():page.get_by_role('button',name='Sign out',exact=True).click();page.get_by_role('button',name='Sign in',exact=True).wait_for(timeout=15000)
   def menu(name):page.get_by_role('radio',name=name,exact=True).check(force=True);page.get_by_role('heading',name=name,exact=True).wait_for();page.wait_for_timeout(800)
   def snap(name):
    page.get_by_text('Source: Synthetic educational integration example',exact=False).scroll_into_view_if_needed() if name=='07_document_search.png' else page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(500);page.screenshot(path=str(OUT/name),clip={'x':0,'y':0,'width':1440,'height':620}) if name in ['02_assessment_quote.png','05_policy.png'] else page.screenshot(path=str(OUT/name),full_page=True)
   def choose(label,value):
    page.get_by_role('combobox',name=label,exact=True).click();page.get_by_role('option',name=value,exact=True).click()
   login('customer')
   for label in ['High blood pressure history','High cholesterol history','Heart disease or attack history']:choose(label,'No')
   page.get_by_text('I am using fictional or public demonstration data.',exact=True).click();snap('01_application.png');page.get_by_role('button',name='Assess and create quote',exact=True).click();page.get_by_text('created and pending review.',exact=False).wait_for(timeout=15000);menu('Quotes');page.get_by_text('Latest score',exact=True).wait_for();snap('02_assessment_quote.png');qid=flow.list_quotes(customer)[0]['quote_id']
   logout();login('reviewer');menu('Quotes');page.get_by_label('Review reason',exact=True).fill('Synthetic demonstration reviewed and approved.');page.get_by_role('button',name='Save review',exact=True).click()
   for _ in range(50):
    if flow.list_quotes(customer)[0]['decision']=='APPROVE':break
    time.sleep(.1)
   snap('03_review.png');logout();login('customer');menu('Quotes');page.get_by_role('button',name='Accept reviewed quote',exact=True).click()
   for _ in range(50):
    if flow.list_quotes(customer)[0]['accepted']:break
    time.sleep(.1)
   snap('04_acceptance.png');logout();login('reviewer');menu('Quotes');page.get_by_role('button',name='Issue accepted policy',exact=True).click();page.get_by_text('issued atomically.',exact=False).wait_for(timeout=15000);menu('Policies');snap('05_policy.png');assert flow.policies(customer)
   logout();login('admin');menu('Documents');page.get_by_label('Document key',exact=True).fill('demo-prevention');page.get_by_label('Document title',exact=True).fill('Diabetes prevention and physical activity');page.get_by_label('Provenance or source note',exact=True).fill('Synthetic educational integration example');page.get_by_label('Or paste document text',exact=True).fill('This synthetic educational document discusses diabetes prevention, physical activity and exercise. It provides information for questions to a qualified professional, not an individual diagnosis.');page.get_by_role('button',name='Queue document analysis',exact=True).click()
   for _ in range(100):
    rows=docs.list(admin)
    if rows and rows[0]['processing_status']=='PROCESSED':break
    time.sleep(.1)
   menu('Quotes');menu('Documents');snap('06_document_analysis.png');page.get_by_role('button',name='Save topic review',exact=True).click();page.get_by_text('Review saved.',exact=False).wait_for();menu('Quotes');menu('Documents');page.get_by_label('Search query',exact=True).fill('diabetes prevention exercise');page.get_by_label('Search query',exact=True).press('Enter');page.get_by_text('Source: Synthetic educational integration example',exact=False).wait_for();snap('07_document_search.png')
   sys.path.insert(0,str(ROOT/'tests'));from test_workflows import TRAIN_FIXTURES
   ids=[]
   for index,(title,label,body) in enumerate(TRAIN_FIXTURES):ids.append(docs.ingest(admin,f'ui-training-{index}',title,body,'Synthetic labeled training integration fixture')[0])
   for _ in range(200):
    if all(next(x for x in docs.list(admin) if x['id']==did)['processing_status']=='PROCESSED' for did in ids):break
    time.sleep(.1)
   job=None
   for did,(_,label,_) in zip(ids,TRAIN_FIXTURES):job=docs.review(admin,did,'APPROVED',[],label) or job
   assert job
   for _ in range(600):
    row=next(x for x in docs.jobs(admin) if x['id']==job)
    if row['state'] in ['SUCCEEDED','FAILED','REJECTED']:break
    time.sleep(.1)
   assert row['state']=='SUCCEEDED',row
   menu('Models and Pipeline');snap('08_training_pipeline.png');page.get_by_role('button',name='Deploy selected validated model',exact=True).click();page.get_by_role('heading',name='Models and Pipeline',exact=True).wait_for();snap('09_model_deployment.png');menu('Audit');snap('10_audit.png')
   result={'status':'PASS','ui_actions':['application','assessment','review','acceptance','atomic issuance','document import','ML analysis','topic confirmation','retrieval','automatic training','admin promotion'],'quote_id':qid,'policies':flow.policies(customer),'training_job':row,'screenshots':sorted(p.name for p in OUT.glob('*.png'))}
   (ROOT/'docs/demo_execution.json').write_text(json.dumps(result,indent=2,default=str));browser.close()
 finally:
  stop.set();worker.join(timeout=20);app.terminate();app.wait(timeout=20);log.close();db.engine.dispose()
