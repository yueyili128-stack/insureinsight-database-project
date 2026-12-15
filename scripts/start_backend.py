"""Container API entry point. The durable worker runs in a separate service."""
from pathlib import Path
import os,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from insureinsight.bootstrap import initialize
from insureinsight.api import create_app
import uvicorn
db=initialize(os.environ['DATABASE_URL'])
uvicorn.run(create_app(db),host='0.0.0.0',port=8000,workers=1,proxy_headers=False)
