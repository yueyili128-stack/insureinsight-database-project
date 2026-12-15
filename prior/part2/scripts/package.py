from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1]
out=ROOT.parent/'Li_p2_su26.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(ROOT.rglob('*')):
  rel=p.relative_to(ROOT)
  if p.is_file() and not {'work','__pycache__','node_modules','.validation'} & set(rel.parts):z.write(p,rel)
with zipfile.ZipFile(out) as z:assert z.testzip() is None
print(out, out.stat().st_size)
