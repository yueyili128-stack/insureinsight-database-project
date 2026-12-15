"""Durable queue worker and optional local inbox watcher."""
import time,json,hashlib
from datetime import timedelta
from sqlalchemy import select
from .pipeline import Worker,Documents
from .service import now
from .config import RUNTIME

def tick(db):
 T=db.table
 with db.session.begin() as s:
  for job in s.scalars(select(T('PipelineJob')).where(T('PipelineJob').state=='RUNNING',T('PipelineJob').started_at<now()-timedelta(minutes=15)).with_for_update(skip_locked=True)):
   job.state='FAILED';job.error_summary='Worker lease expired; inspect and retry with a new source version';job.finished_at=now()
   if job.document_id:s.get(T('DocumentVersion'),job.document_id).processing_status='FAILED'
  admin=s.scalar(select(T('AppUser').id).where(T('AppUser').username=='admin',T('AppUser').active==True))
 docs=Documents(db)
 for path in sorted((RUNTIME/'inbox').glob('*.txt')):
  marker=path.with_suffix('.processed.json');raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
  if marker.exists() and json.loads(marker.read_text()).get('sha256')==digest:continue
  try:
   document_id,created=docs.ingest(admin,path.stem,path.stem,raw.decode('utf-8'),'Local watched inbox; uploader must supply public or synthetic material');marker.write_text(json.dumps({'sha256':digest,'document_id':document_id}))
  except (ValueError,UnicodeError) as exc:
   (RUNTIME/'quarantine'/f'{path.stem}.error.json').write_text(json.dumps({'error':str(exc),'sha256':digest}));marker.write_text(json.dumps({'sha256':digest,'status':'REJECTED'}))
 return Worker(db).run_one()

def loop(db,stop=None,interval=2):
 while stop is None or not stop.is_set():
  try:tick(db)
  except Exception:
   import logging;logging.exception('Pipeline tick failed; the next interval will retry')
  if stop is not None:stop.wait(interval)
  else:time.sleep(interval)
