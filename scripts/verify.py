"""Run the integration suite against an isolated native PostgreSQL database."""
from pathlib import Path
import sys,os,tempfile,unittest,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
# Set runtime before importing configuration or services.
os.environ['INSUREINSIGHT_RUNTIME']=tempfile.mkdtemp(prefix='insureinsight-test-')
os.environ.setdefault('DEMO_PASSWORD','Temporary-test-only-password-2026')
from insureinsight.localdb import local_postgres
from insureinsight.config import ROOT
with local_postgres(port=55436) as url:
 os.environ['DATABASE_URL']=url
 from insureinsight.bootstrap import initialize
 db=initialize(url);db.engine.dispose();suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=2).run(suite)
 (ROOT/'docs/test_summary.json').write_text(json.dumps({'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'passed':result.wasSuccessful(),'database':'Actual PostgreSQL 16.2; isolated inherited schema and Part IV migration'},indent=2))
 if not result.wasSuccessful():sys.exit(1)
