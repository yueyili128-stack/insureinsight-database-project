"""Restore the deduplicated Part II CSV from the identical retained Part III source."""
from pathlib import Path
import hashlib,shutil
r=Path(__file__).resolve().parents[1]
a=r/'prior/part2/data_lake/raw/cdc_indicators.csv';b=r/'prior/part3/data/raw/cdc_indicators.csv'
expected="9f71fda9d4ae5f4878c99b9233b6a16accfa9a17c194116a6b78100540934964"
if hashlib.sha256(b.read_bytes()).hexdigest()!=expected:raise SystemExit('Canonical source hash mismatch')
if a.exists():
 if hashlib.sha256(a.read_bytes()).hexdigest()!=expected:raise SystemExit('Existing Part II file differs; refusing to overwrite')
else:a.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(b,a)
print('Part II CSV restored or already identical.')
