"""Local full-stack launcher; PostgreSQL persists under runtime/."""
from pathlib import Path
import os,sys,threading
from contextlib import nullcontext
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
def main():
 if not os.environ.get('DEMO_PASSWORD'):
  import getpass
  os.environ['DEMO_PASSWORD']=getpass.getpass('Choose a private demo password (12+ characters): ')
 from insureinsight.localdb import local_postgres
 external=os.environ.get('DATABASE_URL');context=nullcontext(external) if external else local_postgres(55435)
 with context as url:
  os.environ['DATABASE_URL']=url
  from insureinsight.bootstrap import initialize
  from insureinsight.worker import loop
  from insureinsight.api import create_app
  import uvicorn
  db=initialize(url);stop=threading.Event();worker=threading.Thread(target=loop,args=(db,stop),daemon=True);worker.start()
  try:uvicorn.run(create_app(db),host='127.0.0.1',port=8000,log_level='info')
  finally:stop.set();worker.join(30);db.engine.dispose()
if __name__=='__main__':main()
