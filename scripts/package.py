"""Build separate full-source and concise-submission archives without secrets."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/'deliverables';OUT.mkdir(exist_ok=True)
excluded={'runtime','.git','.github','.venv','__pycache__','.pytest_cache'}
files=[p for p in ROOT.rglob('*') if p.is_file() and not excluded.intersection(p.relative_to(ROOT).parts) and not (p.parent==ROOT and p.suffix in {'.zip','.docx'}) and p.name != '.env' and p != ROOT/'prior/part2/data_lake/raw/cdc_indicators.csv' and p != ROOT/'FILE_MANIFEST.json' and p.suffix not in {'.pyc','.log','.tmp'}]
manifest={str(p.relative_to(ROOT)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(files)}
(ROOT/'FILE_MANIFEST.json').write_text(json.dumps(manifest,indent=2));files.append(ROOT/'FILE_MANIFEST.json')
source=OUT/'InsureInsight_Full_Source.zip'
with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(files):z.write(p,'InsureInsight/'+str(p.relative_to(ROOT)))
with zipfile.ZipFile(source) as z:
 assert z.testzip() is None
 for name in ['insureinsight/api.py','scripts/docker_smoke.py','web/app.mjs','docs/Li_Part4_Report.docx']:assert 'InsureInsight/'+name in z.namelist()
 assert 'InsureInsight/app.py' not in z.namelist()
# Full runnable source is intentionally retained separately, not discarded.
selected=['docs/Li_Part4_Report.docx','docs/Local_Startup.md','docs/Windows_Docker_Check.md','docs/test_summary.json','docs/Browser_Demo_Verification.json','docs/Persistence_Evidence.json','docs/orm_benchmark.json','docs/Delivery_Checklist.md','docs/docker_acceptance.json','docs/Public_UI_Verification.json','docs/Database_Write_Evidence.json','docs/Database_Write_Query.sql','docs/Database_Write_Output.txt']
path=OUT/'Li_final-project_fa26.zip'
with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 z.writestr('START_HERE.txt','InsureInsight — individual Part IV submission\n\nRead Li_Part4_Report.docx first.\nRepository: https://github.com/yueyili128-stack/insureinsight-database-project\nWebsite: https://yueyili128-stack.github.io/insureinsight-database-project/\n\nThe full runnable source is retained separately in InsureInsight_Full_Source.zip. The repository and public website are synchronized; Delivery_Checklist.md records the verification scope.\n\nLocal Docker guide: Local_Startup.md and Windows_Docker_Check.md.\nEvidence includes native PostgreSQL integration, browser-engine parity, native restart persistence and ORM measurement. Owner-run Docker acceptance passed, including actual worker training and restart persistence; docker_acceptance.json contains the evidence. Post-deployment public workflow testing passed; see Public_UI_Verification.json for the tested scope.\n')
 for rel in selected:
  p=ROOT/rel
  if p.exists():z.write(p,p.name)
with zipfile.ZipFile(path) as z:assert z.testzip() is None
for p in [source,path]:print(json.dumps({'file':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))
