"""Export the frozen health forest and parity fixtures; no retraining."""
from pathlib import Path
import sys,json,hashlib
import numpy as np,pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from insureinsight.inference import initial_model,FEATURES,SELECTION,assess,calculate
root=Path(__file__).resolve().parents[1];m=initial_model('health')
trees=[]
for est in m.estimators_:
 t=est.tree_;v=t.value[:,0,:];p=v[:,1]/v.sum(axis=1)
 trees.append({'left':t.children_left.tolist(),'right':t.children_right.tolist(),'feature':t.feature.tolist(),'threshold':t.threshold.tolist(),'probability':p.tolist()})
export={'version':'p3-health-v2','features':FEATURES,'boundaries':SELECTION['quote_boundaries'],'trees':trees,'input_precision':'float32','source_sha256':hashlib.sha256((root/'prior/part3/models/health_classifier.joblib').read_bytes()).hexdigest()}
(root/'web/assets/health_forest.json').write_text(json.dumps(export,separators=(',',':')))
rng=np.random.default_rng(2433);samples=[]
for i in range(300):
 v={k:float(rng.uniform(12,70)) if k=='BMI' else int(rng.integers(1,14)) if k=='Age' else int(rng.integers(1,6)) if k=='GenHlth' else int(rng.integers(0,2)) for k in FEATURES};samples.append(v)
# Include exact split thresholds and nearby float32 values to check routing precision.
for threshold in sorted(set(t for tree in trees for f,t in zip(tree['feature'],tree['threshold']) if f==FEATURES.index('BMI')))[:150]:
 for val in [threshold,np.nextafter(np.float32(threshold),np.float32(-np.inf)).item(),np.nextafter(np.float32(threshold),np.float32(np.inf)).item()]:
  if 12<=val<=70:samples.append(dict(BMI=val,Age=8,GenHlth=3,PhysActivity=1,Smoker=0,HighBP=0,HighChol=0,HeartDiseaseorAttack=0))
probs=m.predict_proba(pd.DataFrame(samples)[FEATURES])[:,1]
fixtures=[]
for i,(v,p) in enumerate(zip(samples,probs)):
 score=assess(v)[1]; coverage=[1000,1005,1015,100000,999999.99,1000000][i%6]
 band,base,rate,monthly=calculate(score,coverage)
 fixtures.append({'inputs':v,'expected':float(p),'coverage':coverage,'pricing':{'score':float(score),'band':band,'base_monthly':float(base),'adjustment':float(rate),'suggested_monthly':float(monthly)}})
(root/'tests/browser_parity.json').write_text(json.dumps(fixtures))
docs=json.loads((root/'prior/part3/data/business_documents.json').read_text());(root/'web/assets/demo_documents.json').write_text(json.dumps(docs))
print('Exported',len(trees),'trees;',len(samples),'parity cases')
