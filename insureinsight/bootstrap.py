"""Non-destructive initialization from the Part III snapshot and additive migration."""
import os,subprocess,shutil
from pathlib import Path
from sqlalchemy import create_engine,text,select
from sqlalchemy.engine import make_url
from .config import ROOT,PRIOR,DATABASE_URL,prepare_runtime
from .security import hash_password

def initialize(url=DATABASE_URL,password=None):
 password=password or os.environ.get('DEMO_PASSWORD')
 if not password or len(password)<12:raise ValueError('Set DEMO_PASSWORD to a private password of at least 12 characters')
 prepare_runtime();engine=create_engine(url)
 with engine.connect() as s:exists=s.scalar(text("SELECT to_regnamespace('insureinsight') IS NOT NULL"))
 if not exists:
  psql=shutil.which('psql')
  if not psql:
   import pgserver
   psql=str(Path(pgserver.__file__).parent/'pginstall/bin/psql')
  parsed=make_url(url);dsn=f'host={parsed.host} port={parsed.port or 5432} user={parsed.username} dbname={parsed.database}';env=os.environ.copy()
  if parsed.password:env['PGPASSWORD']=parsed.password
  subprocess.run([psql,dsn,'-v','ON_ERROR_STOP=1','-f',str(PRIOR/'sql/database_snapshot.sql')],env=env,check=True,capture_output=True)
 with engine.connect() as s:installed=s.scalar(text('SELECT to_regclass(\'insureinsight."AppUser"\') IS NOT NULL'))
 if not installed:
  with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as s:s.exec_driver_sql((ROOT/'sql/part4_migration.sql').read_text())
 engine.dispose()
 from .db import Database
 db=Database(url);T=db.table
 with db.session.begin() as s:
  for name in ['health','text']:
   if not s.get(T('ModelDeployment'),name):
    model=s.scalar(select(T('ModelVersion')).where(T('ModelVersion').model_name==name,T('ModelVersion').version_tag==('p3-health-v2' if name=='health' else 'p3-v1')))
    if not model:raise ValueError('Compatible Part III model registration was not found')
    s.add(T('ModelDeployment')(model_name=name,model_version_id=model.id))
  for username,role in [('customer','CUSTOMER'),('customer2','CUSTOMER'),('reviewer','REVIEWER'),('admin','ADMIN')]:
   if s.scalar(select(T('AppUser')).where(T('AppUser').username==username)):continue
   customer=None
   if role=='CUSTOMER':customer=T('Customer')(party_type='PERSON',display_name='Part IV Demo '+username.title(),status='ACTIVE');s.add(customer);s.flush()
   s.add(T('AppUser')(username=username,password_hash=hash_password(password),role=role,customer_id=customer.id if customer else None,active=True))
 return db
