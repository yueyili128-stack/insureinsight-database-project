"""Isolated real-backend review server for screenshot verification (not production)."""
from pathlib import Path
import os,sys,tempfile,threading,argparse
parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=int(os.environ.get('PORT','4173')));args,_=parser.parse_known_args()
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['INSUREINSIGHT_RUNTIME']=tempfile.mkdtemp(prefix='insureinsight-api-review-')
os.environ['DEMO_PASSWORD']='Temporary-UI-test-password-2026'
from insureinsight.localdb import local_postgres
with local_postgres(55439) as url:
 os.environ['DATABASE_URL']=url
 from insureinsight.bootstrap import initialize
 from insureinsight.api import create_app
 from insureinsight.worker import loop
 import uvicorn
 db=initialize(url);stop=threading.Event();thread=threading.Thread(target=loop,args=(db,stop),daemon=True);thread.start()
 try:uvicorn.run(create_app(db),host='0.0.0.0',port=args.port,log_level='warning')
 finally:stop.set();thread.join(30);db.engine.dispose()
