from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[1]
PRIOR=ROOT/'prior/part3'
RUNTIME=Path(os.environ.get('INSUREINSIGHT_RUNTIME',str(ROOT/'runtime'))).resolve()
DATABASE_URL=os.environ.get('DATABASE_URL','postgresql+psycopg://agent@127.0.0.1:55435/postgres')
def prepare_runtime():
 for name in ['objects','models','inbox','quarantine']: (RUNTIME/name).mkdir(parents=True,exist_ok=True)
