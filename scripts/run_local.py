"""Start PostgreSQL if needed, initialize, then run Streamlit and the queue worker."""
from pathlib import Path
import os,sys,subprocess,threading
from contextlib import nullcontext
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from insureinsight.config import ROOT

def main():
 if 'DEMO_PASSWORD' not in os.environ:
  import getpass
  os.environ['DEMO_PASSWORD']=getpass.getpass('Choose a private demo password (12+ characters): ')
 external=os.environ.get('DATABASE_URL')
 from insureinsight.localdb import local_postgres
 context=nullcontext(external) if external else local_postgres()
 with context as url:
  os.environ['DATABASE_URL']=url
  from insureinsight.bootstrap import initialize
  from insureinsight.worker import loop
  db=initialize(url);stop=threading.Event();thread=threading.Thread(target=loop,args=(db,stop),daemon=True);thread.start()
  print('Accounts: customer, customer2, reviewer, admin. Use the password you chose. Open http://localhost:8501')
  try:subprocess.run([sys.executable,'-m','streamlit','run',str(ROOT/'app.py'),'--server.address','127.0.0.1','--server.port','8501','--server.headless','true','--browser.gatherUsageStats','false'],check=True,env=os.environ.copy())
  finally:stop.set();thread.join(timeout=20);db.engine.dispose()
if __name__=='__main__':main()
