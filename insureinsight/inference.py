import hashlib,json,math
from decimal import Decimal,ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path
import joblib,pandas as pd
from .config import PRIOR,RUNTIME
from .rules import COVERAGE_MIN,COVERAGE_MAX
EVIDENCE=json.loads((PRIOR/'results/Evaluation.json').read_text())
HEALTH=EVIDENCE['results/health_metrics.json'];FEATURES=HEALTH['features']
SELECTION=EVIDENCE['results/health_revision/frozen_selection.json']
REGISTRY=json.loads((PRIOR/'models/model_registry.json').read_text())
@lru_cache(maxsize=16)
def trusted_model(path,digest):
 path=Path(path)
 if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Model integrity verification failed')
 return joblib.load(path)
def initial_model(name):
 item=next(x for x in REGISTRY if x['name']==name);return trusted_model(str(PRIOR/item['artifact']),item['sha256'])
def validate_health(values):
 if set(values)!=set(FEATURES):raise ValueError('All eight required health fields must be provided')
 out={}
 for key in FEATURES:
  value=values[key]
  if value is None or not isinstance(value,(int,float)) or not math.isfinite(value):raise ValueError(f'{key} must contain a known finite number')
  if key=='BMI':valid=12<=value<=70
  elif key=='Age':valid=value==int(value) and 1<=value<=13
  elif key=='GenHlth':valid=value==int(value) and 1<=value<=5
  else:valid=value in (0,1)
  if not valid:raise ValueError(f'{key} is outside the supported demonstration range')
  out[key]=float(value)
 return out
def assess(values):
 values=validate_health(values);p=float(initial_model('health').predict_proba(pd.DataFrame([values])[FEATURES])[0,1]);score=Decimal(str(p)).quantize(Decimal('.000001'),ROUND_HALF_UP);a,b=map(Decimal,map(str,SELECTION['quote_boundaries']));band='LOW' if score<a else 'MEDIUM' if score<b else 'HIGH';return values,score,band
def calculate(score,coverage):
 coverage=Decimal(str(coverage))
 if not coverage.is_finite() or coverage<COVERAGE_MIN or coverage>COVERAGE_MAX or coverage!=coverage.quantize(Decimal('.01')):raise ValueError('Coverage must be USD 1,000 to 1,000,000 with at most two decimal places')
 a,b=map(Decimal,map(str,SELECTION['quote_boundaries']));band='LOW' if score<a else 'MEDIUM' if score<b else 'HIGH';rate={'LOW':Decimal('0'),'MEDIUM':Decimal('.1'),'HIGH':Decimal('.2')}[band];base=(Decimal('100')*coverage/Decimal('100000')).quantize(Decimal('.01'),ROUND_HALF_UP);return band,base,rate,(base*(1+rate)).quantize(Decimal('.01'),ROUND_HALF_UP)
