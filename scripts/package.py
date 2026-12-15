"""Build the submission without runtime state, credentials or build caches."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/'deliverables';OUT.mkdir(exist_ok=True)
excluded={'runtime','.git','.venv','__pycache__','.pytest_cache'}
files=[p for p in ROOT.rglob('*') if p.is_file() and not excluded.intersection(p.relative_to(ROOT).parts) and p.name != '.env' and p != ROOT/'prior/part2/data_lake/raw/cdc_indicators.csv' and p != ROOT/'FILE_MANIFEST.json' and p.suffix not in {'.pyc','.log','.tmp'}]
manifest={str(p.relative_to(ROOT)):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(files)}
# Retained Part III's original manifest remains inside that prior submission.
(ROOT/'FILE_MANIFEST.json').write_text(json.dumps(manifest,indent=2));files.append(ROOT/'FILE_MANIFEST.json')
path=OUT/'Li_final-project_fa26.zip'
with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in sorted(files):z.write(p,'InsureInsight/'+str(p.relative_to(ROOT)))
with zipfile.ZipFile(path) as z:
 assert z.testzip() is None
 assert 'InsureInsight/app.py' in z.namelist()
 assert 'InsureInsight/docs/Li_Part4_Report.docx' in z.namelist()
print(json.dumps({'file':str(path),'bytes':path.stat().st_size,'archive_files':len(files),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},indent=2))
