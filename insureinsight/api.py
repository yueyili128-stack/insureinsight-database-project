"""Authenticated HTTP adapter over existing business services. No schema changes."""
import hashlib,secrets,time,threading,os,io,re,json,uuid,logging
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
from fastapi import FastAPI,Depends,HTTPException,Request,Response,Query
from fastapi.responses import JSONResponse,StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel,Field,ConfigDict,StrictFloat,StrictInt
from sqlalchemy import select,text as sqltext,func
from .security import Auth,AccessDenied,check_password
from .service import Workflow,record
from .pipeline import Documents,Worker
from .inference import FEATURES,SELECTION
from .config import ROOT,PRIOR
from .rules import COVERAGE_MIN,COVERAGE_MAX,REVIEW_REASON_MAX_LENGTH

class Input(BaseModel):
 model_config=ConfigDict(extra='forbid')
class Login(Input):
 username:str=Field(min_length=1,max_length=80)
 password:str=Field(min_length=1,max_length=256)
class Application(Input):
 plan_id:int=1
 coverage:Decimal=Field(ge=COVERAGE_MIN,le=COVERAGE_MAX,max_digits=12,decimal_places=2)
 health:dict[str,StrictInt|StrictFloat]
 request_key:str=Field(min_length=8,max_length=100)
 fictional_data:bool
class Review(Input):
 decision:str
 reason:str=Field(min_length=1,max_length=REVIEW_REASON_MAX_LENGTH)
 amount:Decimal|None=None
class DocumentInput(Input):
 key:str=Field(min_length=1,max_length=120)
 title:str=Field(min_length=1,max_length=200)
 body:str=Field(min_length=20,max_length=100000)
 source_note:str=Field(min_length=1,max_length=1000)
 fictional_or_public:bool
class DocumentReview(Input):
 decision:str
 topics:list[str]=Field(default_factory=list,max_length=5)
 label:int|None=Field(default=None,ge=1,le=5)
class Deployment(Input):
 model_id:int
class Demo(Input):
 request_key:str=Field(min_length=8,max_length=80)

class Sessions:
 """One API process, one-hour expiring opaque sessions; restart invalidates all."""
 def __init__(self):self.data={};self.attempts={};self.lock=threading.Lock()
 def issue(self,uid):
  token=secrets.token_urlsafe(32)
  with self.lock:
   self.data={k:v for k,v in self.data.items() if v[1]>time.monotonic()}
   if len(self.data)>=1000:raise HTTPException(429,'Session capacity reached')
   self.data[hashlib.sha256(token.encode()).hexdigest()]=(uid,time.monotonic()+3600)
  return token
 def resolve(self,token):
  with self.lock:item=self.data.get(hashlib.sha256(token.encode()).hexdigest())
  if not item or item[1]<=time.monotonic():raise HTTPException(401,'Session expired; sign in again')
  return item[0]
 def revoke(self,token):
  with self.lock:self.data.pop(hashlib.sha256(token.encode()).hexdigest(),None)
 def throttle(self,key):
  with self.lock:
   current=time.monotonic();self.attempts={k:v for k,v in self.attempts.items() if v[-1]>current-60}
   attempts=[x for x in self.attempts.get(key,[]) if x>current-60]
   if len(attempts)>=10:raise HTTPException(429,'Too many sign-in attempts; wait one minute')
   if len(self.attempts)>=4096 and key not in self.attempts:raise HTTPException(429,'Sign-in capacity reached; retry later')
   self.attempts[key]=attempts+[current]

def create_app(database):
 db=database;auth=Auth(db);flow=Workflow(db);docs=Documents(db);sessions=Sessions()
 app=FastAPI(title='InsureInsight API',version='4.2',docs_url='/api/docs',redoc_url=None,openapi_url='/api/openapi.json')
 origins=[x.strip() for x in os.environ.get('FRONTEND_ORIGINS','http://127.0.0.1:8000,http://localhost:8000,https://yueyili128-stack.github.io').split(',') if x.strip()]
 app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=False,allow_methods=['GET','POST','OPTIONS'],allow_headers=['Authorization','Content-Type'],expose_headers=['Content-Disposition'])
 @app.middleware('http')
 async def security_headers(request,call_next):
  if int(request.headers.get('content-length','0') or 0)>1048576:return JSONResponse({'detail':'Request too large'},413)
  response=await call_next(request);response.headers['X-Content-Type-Options']='nosniff';response.headers['Referrer-Policy']='no-referrer'
  if request.url.path.startswith('/api/'):response.headers['Cache-Control']='no-store'
  return response
 @app.exception_handler(AccessDenied)
 async def denied(request,exc):return JSONResponse({'detail':str(exc)},403)
 @app.exception_handler(ValueError)
 async def invalid(request,exc):return JSONResponse({'detail':str(exc)},400)
 def bearer(request:Request):
  h=request.headers.get('authorization','')
  if not h.startswith('Bearer '):raise HTTPException(401,'Sign in to continue')
  return h[7:]
 def uid(request:Request):
  ident=sessions.resolve(bearer(request))
  with db.session() as s:auth.require(s,ident,{'ADMIN','REVIEWER','CUSTOMER'})
  return ident
 def staff(ident):
  with db.session() as s:return auth.require(s,ident,{'ADMIN','REVIEWER'})
 def admin(ident):
  with db.session() as s:return auth.require(s,ident,{'ADMIN'})
 def quote_detail(ident,qid):
  T=db.table
  with db.session() as s:
   u=auth.require(s,ident,{'ADMIN','REVIEWER','CUSTOMER'});q=s.get(T('Quote'),qid)
   if not q:raise HTTPException(404,'Quote not found')
   a=s.get(T('InsuranceApplication'),q.application_id)
   if u.role=='CUSTOMER' and a.customer_id!=u.customer_id:raise AccessDenied('This quote belongs to another customer')
   h=s.get(T('HealthAssessment'),q.assessment_id);r=s.scalar(select(T('QuoteReview')).where(T('QuoteReview').quote_id==qid));events=s.scalars(select(T('ApplicationEvent')).where(T('ApplicationEvent').quote_id==qid)).all()
   return dict(quote_id=qid,application_id=a.id,coverage=str(a.coverage_amount),score=str(h.probability),band=h.risk_tier,inputs=q.calculation_snapshot.get('input_features'),model=q.calculation_snapshot.get('model_version'),rule=q.calculation_snapshot.get('rule_version'),base_monthly=str(q.base_premium),adjustment=str(q.adjustment),suggested_monthly=str(q.suggested_premium),decision=r.decision if r else None,review_reason=r.reason if r else None,approved_monthly=str(r.approved_premium) if r and r.approved_premium else None,accepted=any(e.event_type=='ACCEPTED' for e in events),contract_id=next((e.contract_id for e in events if e.event_type=='ISSUED'),None),created_at=q.created_at,simulation=True)
 @app.get('/api/health')
 def health():
  with db.engine.connect() as c:c.execute(sqltext('SELECT 1'))
  return {'status':'ok','storage':'PostgreSQL','schema_tables':len(db.classes),'version':'4.2'}
 @app.post('/api/login')
 def login(value:Login,request:Request):
  sessions.throttle(request.client.host if request.client else 'unknown')
  try:ident=auth.login(value.username,value.password)
  except AccessDenied:raise HTTPException(401,'Invalid username or password')
  with db.session() as s:u=auth.require(s,ident,{'ADMIN','REVIEWER','CUSTOMER'});user=dict(id=u.id,username=u.username,role=u.role)
  return dict(access_token=sessions.issue(ident),token_type='bearer',expires_in=3600,user=user)
 @app.post('/api/logout')
 def logout(request:Request,ident=Depends(uid)):sessions.revoke(bearer(request));return {'signed_out':True}
 @app.get('/api/me')
 def me(ident=Depends(uid)):
  with db.session() as s:u=auth.require(s,ident,{'ADMIN','REVIEWER','CUSTOMER'});return dict(id=u.id,username=u.username,role=u.role)
 @app.get('/api/products')
 def products(ident=Depends(uid)):
  T=db.table
  with db.session() as s:
   q=select(T('ProductPlan').id,T('ProductPlan').plan_name).join(T('PricingRuleSet'),T('PricingRuleSet').plan_id==T('ProductPlan').id).where(T('PricingRuleSet').version_tag==SELECTION['quote_rule_version'])
   return [dict(r) for r in s.execute(q).mappings()]
 @app.post('/api/applications')
 def submit(value:Application,ident=Depends(uid)):
  if not value.fictional_data:raise ValueError('Use fictional demonstration data only')
  qid=flow.submit(ident,value.plan_id,value.coverage,value.health,value.request_key);return quote_detail(ident,qid)
 @app.get('/api/quotes')
 def quotes(ident=Depends(uid)):return flow.list_quotes(ident)
 @app.get('/api/quotes/{qid}')
 def quote(qid:int,ident=Depends(uid)):return quote_detail(ident,qid)
 @app.post('/api/quotes/{qid}/review')
 def review(qid:int,value:Review,ident=Depends(uid)):
  flow.review(ident,qid,value.decision,value.reason,value.amount);return quote_detail(ident,qid)
 @app.post('/api/quotes/{qid}/accept')
 def accept(qid:int,ident=Depends(uid)):
  flow.accept(ident,qid);return quote_detail(ident,qid)
 @app.post('/api/quotes/{qid}/issue')
 def issue(qid:int,ident=Depends(uid)):
  flow.issue(ident,qid);return quote_detail(ident,qid)
 @app.get('/api/quotes/{qid}/download')
 def download(qid:int,format:str='json',ident=Depends(uid)):
  data=jsonable_encoder(quote_detail(ident,qid));headers={'Content-Disposition':f'attachment; filename="InsureInsight_Quote_{qid}.{format}"'}
  if format=='json':return Response(json.dumps(data,indent=2),media_type='application/json',headers=headers)
  if format!='pdf':raise ValueError('Choose JSON or PDF')
  from reportlab.lib.pagesizes import letter
  from reportlab.pdfgen import canvas
  b=io.BytesIO();c=canvas.Canvas(b,pagesize=letter);y=750;c.setFont('Helvetica-Bold',18);c.drawString(50,y,'InsureInsight assessment and quote');y-=35;c.setFont('Helvetica',11)
  for k,v in data.items():
   lines=[f'{k}: {v}'] if k!='inputs' else [f'input {key}: {val}' for key,val in (v or {}).items()]
   for line in lines:
    if y<60:c.showPage();c.setFont('Helvetica',11);y=750
    c.drawString(50,y,line[:100]);y-=19
  c.save();return Response(b.getvalue(),media_type='application/pdf',headers=headers)
 @app.get('/api/policies')
 def policies(ident=Depends(uid)):return flow.policies(ident)
 @app.get('/api/documents')
 def documents(ident=Depends(uid)):return docs.list(ident)
 @app.post('/api/documents')
 def ingest(value:DocumentInput,ident=Depends(uid)):
  if not value.fictional_or_public:raise ValueError('Use public or fictional documents only')
  did,created=docs.ingest(ident,value.key,value.title,value.body,value.source_note);return dict(document_id=did,created=created)
 @app.get('/api/documents/{did}')
 def document(did:int,ident=Depends(uid)):
  T=db.table
  with db.session() as s:
   u=auth.require(s,ident,{'ADMIN','REVIEWER','CUSTOMER'});d=s.get(T('DocumentVersion'),did)
   if not d:raise HTTPException(404,'Document not found')
   if u.role=='CUSTOMER' and d.review_status!='APPROVED':raise AccessDenied('Document is not approved')
   links=re.findall(r'https?://[^\s<>]+',d.source_note)
   return dict(id=d.id,title=d.title,key=d.document_key,body=docs.body(s,d),source=d.source_note,source_urls=links,review_status=d.review_status,processing_status=d.processing_status,topics=d.business_topics,label=d.training_label)
 @app.post('/api/documents/{did}/review')
 def doc_review(did:int,value:DocumentReview,ident=Depends(uid)):
  job=docs.review(ident,did,value.decision,value.topics,value.label);return {'training_job_id':job}
 @app.get('/api/search')
 def search(q:str=Query(default='',max_length=200),ident=Depends(uid)):return docs.search(ident,q)
 @app.get('/api/jobs')
 def jobs(ident=Depends(uid)):return docs.jobs(ident)
 @app.get('/api/models')
 def models(ident=Depends(uid)):return docs.models(ident)
 @app.post('/api/training')
 def train(ident=Depends(uid)):return {'job_id':docs.request_training(ident)}
 @app.post('/api/models/deploy')
 def deploy(value:Deployment,ident=Depends(uid)):docs.deploy(ident,value.model_id);return {'deployed_model_id':value.model_id}
 @app.get('/api/audit')
 def audit(ident=Depends(uid)):
  admin(ident);T=db.table
  with db.session() as s:return [dict(id=a.id,action=a.action,actor_id=a.actor_id,entity=a.entity_type,entity_id=a.entity_id,details=a.details,created_at=a.created_at) for a in s.scalars(select(T('AuditEvent')).order_by(T('AuditEvent').id.desc()).limit(100))]
 @app.post('/api/demo/workflow')
 def demo(value:Demo,ident=Depends(uid)):
  admin(ident);T=db.table
  with db.session.begin() as s:
   customer=s.scalar(select(T('AppUser')).where(T('AppUser').username=='customer',T('AppUser').active==True));record(s,db,ident,'DEMO_ORCHESTRATION','AppUser',customer.id,{'request_key':value.request_key,'purpose':'Administrator-run synthetic workflow with delegated demo customer actions'})
  vals=dict(BMI=26,Age=8,GenHlth=3,PhysActivity=1,Smoker=0,HighBP=0,HighChol=0,HeartDiseaseorAttack=0)
  qid=flow.submit(customer.id,1,100000,vals,'demo-'+value.request_key);q=quote_detail(ident,qid)
  if not q['decision']:flow.review(ident,qid,'APPROVE','Administrator-orchestrated synthetic end-to-end demonstration')
  flow.accept(customer.id,qid);cid=flow.issue(ident,qid)
  return {'steps':['survey saved','assessment saved','quote saved','review saved','acceptance saved','contract/benefit/parties/premium issued'],'quote':quote_detail(ident,qid),'contract_id':cid,'database':'PostgreSQL'}
 @app.post('/api/demo/documents')
 def seed(ident=Depends(uid)):
  admin(ident);results=[]
  entries=json.loads((PRIOR/'data/business_documents.json').read_text());W=Worker(db)
  for d in entries:
   note=d['source'] if d.get('is_synthetic') else ('Public NIH NIDDK source snapshot: https://www.niddk.nih.gov/health-information/diabetes/overview/'+('risk-factors-type-2-diabetes' if 'risk' in d['id'] else 'preventing-type-2-diabetes'))
   did,created=docs.ingest(ident,'library-'+d['id'],d['title'],d['text'],note);results.append({'id':did,'created':created})
  return {'documents':results,'note':'Queued for actual worker analysis. Review each document before customer retrieval.'}
 if (ROOT/'web').exists():app.mount('/',StaticFiles(directory=ROOT/'web',html=True),name='frontend')
 return app
