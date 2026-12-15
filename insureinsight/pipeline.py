"""Versioned document ingestion and a durable, explicitly gated training queue."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,re,os,tempfile
import joblib,pandas as pd,numpy as np
from sqlalchemy import select,text,func
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from .config import ROOT,PRIOR,RUNTIME,prepare_runtime
from .security import Auth
from .inference import trusted_model
from .service import record,now
import sys
sys.path.insert(0,str(PRIOR/'src'))
from business_text import route,retrieve
LABELS={1:'neoplasms',2:'digestive system diseases',3:'nervous system diseases',4:'cardiovascular diseases',5:'general pathological conditions'}
MIN_LABELS=5

def atomic_bytes(path,payload):
 path.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:f.write(payload);name=f.name
 os.replace(name,path)

def normalized(value):return hashlib.sha256(re.sub(r'\s+',' ',value.lower()).strip().encode()).hexdigest()

class Documents:
 def __init__(self,db):self.db=db;self.auth=Auth(db);prepare_runtime()
 def ingest(self,user_id,key,title,body,source_note):
  if not key.strip() or not title.strip() or not source_note.strip():raise ValueError('Document key, title and provenance are required')
  if len(key)>120 or len(title)>200 or len(source_note)>1000:raise ValueError('Document metadata is too long')
  if not 20<=len(body)<=100000 or '\x00' in body:raise ValueError('Provide 20 to 100,000 characters of UTF-8 text without NUL bytes')
  payload=body.encode('utf-8');digest=hashlib.sha256(payload).hexdigest();T=self.db.table
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'ADMIN','REVIEWER'});lock=int(hashlib.sha256(key.encode()).hexdigest()[:15],16);s.execute(text('SELECT pg_advisory_xact_lock(:key)'),{'key':lock})
   existing=s.scalar(select(T('DocumentVersion')).where(T('DocumentVersion').sha256==digest))
   if existing:return existing.id,False
   source=s.scalar(select(T('DataSource')).where(T('DataSource').source_key=='part4-documents'))
   if not source:
    source=T('DataSource')(source_key='part4-documents',publisher='User-provided educational material',source_url='local-document-ingestion',rights_statement='Uploader must have rights; provenance retained; public or synthetic demo text only',data_class='PUBLIC_OR_SYNTHETIC');s.add(source);s.flush()
   run=T('IngestionRun')(started_at=now(),completed_at=now(),status='SUCCEEDED',pipeline_version='p4-doc-v1');s.add(run);s.flush()
   object_key='objects/'+digest+'.txt';atomic_bytes(RUNTIME/object_key,payload)
   obj=s.scalar(select(T('LakeObject')).where(T('LakeObject').object_key==object_key))
   if not obj:
    obj=T('LakeObject')(source_id=source.id,run_id=run.id,object_key=object_key,layer='curated',mime_type='text/plain',byte_size=len(payload),sha256=digest,retrieved_at=now());s.add(obj);s.flush()
   doc=T('DocumentVersion')(document_key=key,title=title,source_note=source_note,sha256=digest,object_id=obj.id,uploaded_by=user.id,processing_status='QUEUED',business_topics=[],review_status='PENDING',created_at=now());s.add(doc);s.flush()
   s.add(T('PipelineJob')(job_type='ANALYZE',document_id=doc.id,requested_by=user.id,payload={},state='QUEUED',created_at=now(),result={}));record(s,self.db,user.id,'DOCUMENT_INGEST','DocumentVersion',doc.id,{'sha256':digest});return doc.id,True
 def list(self,user_id):
  T=self.db.table;D,A=[T(x) for x in ['DocumentVersion','DocumentAnalysis']]
  with self.db.session() as s:
   user=self.auth.require(s,user_id,{'ADMIN','REVIEWER','CUSTOMER'});query=select(D.id,D.document_key,D.title,D.source_note,D.processing_status,D.review_status,D.business_topics,D.training_label,D.created_at,A.topic_label,A.model_version_id).outerjoin(A,A.id==D.analysis_id)
   if user.role=='CUSTOMER':query=query.where(D.review_status=='APPROVED')
   return [dict(x) for x in s.execute(query.order_by(D.created_at.desc(),D.id.desc()).limit(100)).mappings()]
 def body(self,s,document):
  obj=s.get(self.db.table('LakeObject'),document.object_id);path=(RUNTIME/obj.object_key).resolve()
  if RUNTIME not in path.parents:raise ValueError('Invalid object path')
  raw=path.read_bytes()
  if hashlib.sha256(raw).hexdigest()!=obj.sha256:raise ValueError('Document integrity check failed')
  return raw.decode('utf-8')
 def labeled(self,s):
  D=self.db.table('DocumentVersion');latest=select(func.max(D.id)).group_by(D.document_key)
  docs=s.scalars(select(D).where(D.id.in_(latest),D.review_status=='APPROVED',D.training_label.is_not(None)).order_by(D.id)).all()
  return [dict(id=d.id,sha256=d.sha256,label=d.training_label,text=self.body(s,d)) for d in docs]
 def queue_training(self,s,user_id,automatic=False):
  T=self.db.table;s.execute(text('SELECT pg_advisory_xact_lock(83529111)'));data=self.labeled(s)
  if len(data)<MIN_LABELS or len(set(x['label'] for x in data))<2:
   if automatic:return None
   raise ValueError('At least five approved labeled current documents spanning two classes are required')
  digest=hashlib.sha256(json.dumps([(x['id'],x['sha256'],x['label']) for x in data]).encode()).hexdigest()
  jobs=s.scalars(select(T('PipelineJob')).where(T('PipelineJob').job_type=='TRAIN').order_by(T('PipelineJob').id.desc())).all()
  if any(j.state in ['QUEUED','RUNNING'] or j.payload.get('dataset_digest')==digest for j in jobs):
   if automatic:return None
   raise ValueError('Training already queued or this exact dataset was already processed')
  deployment=s.get(T('ModelDeployment'),'text');job=T('PipelineJob')(job_type='TRAIN',requested_by=user_id,state='QUEUED',created_at=now(),result={},payload={'dataset_digest':digest,'document_ids':[x['id'] for x in data],'baseline_model_id':deployment.model_version_id});s.add(job);s.flush();record(s,self.db,user_id,'TRAIN_QUEUED','PipelineJob',job.id,{'automatic':automatic});return job.id
 def review(self,user_id,document_id,decision,topics,label=None):
  if decision not in ['APPROVED','REJECTED']:raise ValueError('Choose approve or reject')
  allowed=set(route('diabetes exercise weight tobacco insurance')['topics'])
  if not set(topics)<=allowed or label not in [None,1,2,3,4,5]:raise ValueError('Invalid topic or training label')
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'ADMIN','REVIEWER'});D=self.db.table('DocumentVersion');doc=s.scalar(select(D).where(D.id==document_id).with_for_update())
   if not doc or doc.processing_status!='PROCESSED':raise ValueError('Wait for successful document analysis')
   if doc.review_status!='PENDING':raise ValueError('Review is final; upload a new document version to correct it')
   doc.review_status=decision;doc.business_topics=topics;doc.reviewed_by=user.id;doc.training_label=label if decision=='APPROVED' else None;s.flush();record(s,self.db,user.id,'DOCUMENT_REVIEW','DocumentVersion',doc.id,{'decision':decision,'training_label':doc.training_label});return self.queue_training(s,user.id,automatic=True)
 def request_training(self,user_id):
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'ADMIN'});return self.queue_training(s,user.id)
 def search(self,user_id,query):
  T=self.db.table
  with self.db.session() as s:
   self.auth.require(s,user_id,{'CUSTOMER','REVIEWER','ADMIN'});D=T('DocumentVersion');latest=select(func.max(D.id)).group_by(D.document_key);docs=s.scalars(select(D).where(D.id.in_(latest),D.review_status=='APPROVED',D.processing_status=='PROCESSED').limit(200)).all();entries=[dict(id=d.id,title=d.title,text=self.body(s,d),source=d.source_note,is_synthetic='synthetic' in d.source_note.lower()) for d in docs]
  results=retrieve(query,entries) if entries else []
  for item in results:item['review_status']='APPROVED'
  return results
 def jobs(self,user_id):
  with self.db.session() as s:
   self.auth.require(s,user_id,{'ADMIN','REVIEWER'});J=self.db.table('PipelineJob');return [dict(id=j.id,type=j.job_type,state=j.state,document_id=j.document_id,result=j.result,error=j.error_summary) for j in s.scalars(select(J).order_by(J.id.desc()).limit(50))]
 def models(self,user_id):
  T=self.db.table
  with self.db.session() as s:
   self.auth.require(s,user_id,{'ADMIN','REVIEWER'});active_id=s.get(T('ModelDeployment'),'text').model_version_id;M=T('ModelVersion');return [dict(id=m.id,name=m.model_name,version=m.version_tag,status=m.status,active=m.id==active_id) for m in s.scalars(select(M).where(M.model_name=='text').order_by(M.id.desc()).limit(20))]
 def deploy(self,user_id,model_id):
  T=self.db.table
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'ADMIN'});deployment=s.scalar(select(T('ModelDeployment')).where(T('ModelDeployment').model_name=='text').with_for_update());model=s.get(T('ModelVersion'),model_id)
   if not model or model.model_name!='text' or model.status!='READY':raise ValueError('Only a validated READY text model can be deployed')
   allowed=model.version_tag=='p3-v1' or s.scalar(select(T('PipelineJob').id).where(T('PipelineJob').state=='SUCCEEDED',T('PipelineJob').result['model_id'].astext==str(model_id)))
   if not allowed:raise ValueError('Candidate has no passing validation evidence')
   load_model(s,self.db,model.id);previous=deployment.model_version_id;deployment.model_version_id=model.id;deployment.changed_by=user.id;deployment.changed_at=now();record(s,self.db,user.id,'MODEL_DEPLOY','ModelVersion',model.id,{'previous_model_id':previous})

def load_model(s,db,model_id):
 model=s.get(db.table('ModelVersion'),model_id);obj=s.get(db.table('LakeObject'),model.artifact_object_id)
 if model.status!='READY':raise ValueError('Model is not ready')
 path=PRIOR/obj.object_key if model.version_tag=='p3-v1' else RUNTIME/obj.object_key
 return trusted_model(str(path.resolve()),obj.sha256)

def training_corpus():
 rawtr=pd.read_parquet(PRIOR/'data/raw/medical_data_train-00000-of-00001.parquet');rawte=pd.read_parquet(PRIOR/'data/raw/medical_data_test-00000-of-00001.parquet');rawtr['key']=rawtr.medical_abstract.map(normalized);rawte['key']=rawte.medical_abstract.map(normalized)
 ambiguous=rawtr.groupby('key').condition_label.nunique();clean=rawtr[~rawtr.key.isin(set(ambiguous[ambiguous>1].index))].drop_duplicates('key');train,val=train_test_split(clean,test_size=.2,random_state=2433,stratify=clean.condition_label)
 protected=set(val.key)|set(rawte.key);return train,val,protected

def fit_candidate(train,val,additional,baseline):
 texts=pd.concat([train.medical_abstract,pd.Series([x['text'] for x in additional])],ignore_index=True);labels=pd.concat([train.condition_label,pd.Series([x['label'] for x in additional])],ignore_index=True)
 model=Pipeline([('tfidf',TfidfVectorizer(stop_words='english',max_features=20000,ngram_range=(1,2),min_df=2,sublinear_tf=True)),('classifier',LinearSVC(C=1,random_state=2433))]);model.fit(texts,labels)
 baseline_f1=float(f1_score(val.condition_label,baseline.predict(val.medical_abstract),average='macro'));candidate_f1=float(f1_score(val.condition_label,model.predict(val.medical_abstract),average='macro'));return model,dict(baseline_validation_macro_f1=baseline_f1,candidate_validation_macro_f1=candidate_f1,allowed_degradation=.02,passed=bool(candidate_f1>=baseline_f1-.02),baseline_train_rows=len(train),new_labeled_rows=len(additional),validation_rows=len(val),selection_scope='Fixed original validation partition; no final test used; repeated validation can overfit and external validation remains absent')

class Worker:
 def __init__(self,db):self.db=db;self.documents=Documents(db)
 def run_one(self):
  T=self.db.table
  with self.db.session.begin() as s:
   J=T('PipelineJob');job=s.scalar(select(J).where(J.state=='QUEUED').order_by(J.created_at,J.id).with_for_update(skip_locked=True).limit(1))
   if not job:return None
   job.state='RUNNING';job.started_at=now();job_id=job.id;kind=job.job_type
  try:
   if kind=='ANALYZE':self.analyze(job_id)
   else:self.train(job_id)
  except Exception as exc:
   with self.db.session.begin() as s:
    job=s.get(T('PipelineJob'),job_id);job.state='FAILED';job.error_summary=str(exc)[:500];job.finished_at=now()
    if job.document_id:s.get(T('DocumentVersion'),job.document_id).processing_status='FAILED'
   return job_id
  return job_id
 def analyze(self,job_id):
  T=self.db.table
  with self.db.session.begin() as s:
   job=s.get(T('PipelineJob'),job_id);doc=s.get(T('DocumentVersion'),job.document_id);body=self.documents.body(s,doc);deployment=s.get(T('ModelDeployment'),'text');model=load_model(s,self.db,deployment.model_version_id);label=int(model.predict([body])[0]);analysis=s.scalar(select(T('DocumentAnalysis')).where(T('DocumentAnalysis').object_id==doc.object_id,T('DocumentAnalysis').model_version_id==deployment.model_version_id))
   if not analysis:
    analysis=T('DocumentAnalysis')(object_id=doc.object_id,model_version_id=deployment.model_version_id,topic_label=LABELS[label],score=None,analyzed_at=now(),usage='Public or synthetic educational routing; not customer medical evidence');s.add(analysis);s.flush()
   doc.analysis_id=analysis.id;doc.processing_status='PROCESSED';doc.business_topics=route(body)['topics'];job.state='SUCCEEDED';job.finished_at=now();job.result={'predicted_label':label,'predicted_topic':LABELS[label],'model_version_id':deployment.model_version_id};record(s,self.db,job.requested_by,'DOCUMENT_ANALYZED','DocumentVersion',doc.id,job.result)
 def train(self,job_id):
  T=self.db.table
  with self.db.session() as s:
   job=s.get(T('PipelineJob'),job_id);payload=job.payload;actor=job.requested_by;docs=self.documents.labeled(s)
   if [x['id'] for x in docs]!=payload['document_ids']:raise ValueError('Training labels changed after enqueue; enqueue a fresh snapshot')
   baseline=load_model(s,self.db,payload['baseline_model_id'])
  train,val,protected=training_corpus();seen=set(train.key);additional=[]
  for item in docs:
   key=normalized(item['text'])
   if key in protected:raise ValueError('New training document overlaps protected validation or test material')
   if key in seen:continue
   seen.add(key);additional.append(item)
  if len(additional)<MIN_LABELS:raise ValueError('Not enough distinct newly labeled documents after leakage checks')
  model,metrics=fit_candidate(train,val,additional,baseline)
  candidate_path=RUNTIME/'models'/f'text-job-{job_id}.joblib';joblib.dump(model,candidate_path);raw=candidate_path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
  with self.db.session.begin() as s:
   job=s.get(T('PipelineJob'),job_id);source=s.scalar(select(T('DataSource')).where(T('DataSource').source_key=='part4-documents'));run=T('IngestionRun')(started_at=now(),completed_at=now(),status='SUCCEEDED',pipeline_version='p4-train-v1');s.add(run);s.flush()
   obj=T('LakeObject')(source_id=source.id,run_id=run.id,object_key='models/'+candidate_path.name,layer='model',mime_type='application/octet-stream',byte_size=len(raw),sha256=digest,retrieved_at=now());s.add(obj);s.flush()
   version=T('ModelVersion')(model_name='text',version_tag=f'p4-text-{job_id}',target_definition='Five-class medical abstract topic classification',feature_schema=['medical_abstract'],thresholds={},artifact_object_id=obj.id,training_manifest=json.dumps(payload),created_at=now(),status='READY' if metrics['passed'] else 'PLANNED');s.add(version);s.flush();job.state='SUCCEEDED' if metrics['passed'] else 'REJECTED';job.finished_at=now();job.result=dict(**metrics,model_id=version.id,sha256=digest);record(s,self.db,actor,'TRAIN_COMPLETED','ModelVersion',version.id,{'passed':metrics['passed']})
