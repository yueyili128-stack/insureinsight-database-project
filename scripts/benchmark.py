"""Compare per-row ORM reads with one joined quote query on identical records."""
from pathlib import Path
import os,sys,tempfile,time,json,statistics,uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['INSUREINSIGHT_RUNTIME']=tempfile.mkdtemp(prefix='insureinsight-benchmark-')
os.environ['DEMO_PASSWORD']='Temporary-benchmark-only-password'
from insureinsight.localdb import local_postgres
from insureinsight.config import ROOT
from sqlalchemy import select,event
with local_postgres(55438) as url:
 os.environ['DATABASE_URL']=url
 from insureinsight.bootstrap import initialize
 from insureinsight.security import Auth
 from insureinsight.service import Workflow
 db=initialize(url);auth=Auth(db);flow=Workflow(db);uid=auth.login('customer',os.environ['DEMO_PASSWORD']);T=db.table
 values=dict(BMI=26,PhysActivity=1,Smoker=0,Age=8,HighBP=0,HighChol=0,HeartDiseaseorAttack=0,GenHlth=3)
 for _ in range(50):flow.submit(uid,1,100000,values,str(uuid.uuid4()))
 def naive():
  with db.session() as s:
   u=auth.require(s,uid,{'CUSTOMER'});A=T('InsuranceApplication');Q=T('Quote');rows=s.scalars(select(Q).join(A,A.id==Q.application_id).where(A.customer_id==u.customer_id).order_by(Q.created_at.desc(),Q.id.desc()).limit(50)).all();out=[]
   for q in rows:
    a=s.get(A,q.application_id);c=s.get(T('Customer'),a.customer_id);h=s.get(T('HealthAssessment'),q.assessment_id)
    # Per-row review/event lookups are a common avoidable ORM pattern.
    r=s.scalar(select(T('QuoteReview')).where(T('QuoteReview').quote_id==q.id));events=s.scalars(select(T('ApplicationEvent')).where(T('ApplicationEvent').quote_id==q.id)).all()
    out.append((q.id,str(h.probability),str(q.suggested_premium)))
   return out
 def optimized():return [(r['quote_id'],str(r['score']),str(r['suggested_monthly'])) for r in flow.list_quotes(uid)]
 assert naive()==optimized()
 results={}
 for name,fn in [('per_row_orm',naive),('joined_orm',optimized)]:
  counts=[];times=[]
  for _ in range(7):
   statements=[]
   def capture(conn,cursor,statement,parameters,context,executemany):
    if statement.lstrip().upper().startswith('SELECT'):statements.append(statement)
   event.listen(db.engine,'before_cursor_execute',capture);start=time.perf_counter()
   try:fn()
   finally:times.append((time.perf_counter()-start)*1000);event.remove(db.engine,'before_cursor_execute',capture)
   counts.append(len(statements))
  results[name]={'select_count':counts,'milliseconds':times,'median_ms':statistics.median(times)}
 results.update(rows=50,runs=7,identical_quote_score_premium_results=True,scope='Warm local PostgreSQL; includes principal authorization; no production scalability claim',schema_tables=len(db.classes))
 (ROOT/'docs/orm_benchmark.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2));db.engine.dispose()
