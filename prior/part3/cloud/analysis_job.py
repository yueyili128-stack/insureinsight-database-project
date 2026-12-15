"""Azure ML batch job: collect, filter and classify public medical text."""
import importlib.util,subprocess,sys
# Runtime dependencies are explicit; no account keys or credentials are embedded.
required={'pandas':'pandas==2.2.3','pyarrow':'pyarrow==18.1.0','sklearn':'scikit-learn==1.5.2','joblib':'joblib==1.4.2'}
missing=[spec for name,spec in required.items() if importlib.util.find_spec(name) is None]
if missing:subprocess.run([sys.executable,'-m','pip','install',*missing],check=True)
from pathlib import Path
import json,urllib.request,hashlib,re,datetime
import pandas as pd,joblib
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.metrics import f1_score,accuracy_score
import argparse
a=argparse.ArgumentParser();a.add_argument('--output',default='outputs');args=a.parse_args()
ROOT=Path(args.output);ROOT.mkdir(parents=True,exist_ok=True)
REVISION='d6afbd7ff4eb215db2470980023d7d7a3dfee7dc'
manifest=[]
def fetch(rel):
 url=f'https://huggingface.co/datasets/TimSchopf/medical_abstracts/resolve/{REVISION}/{rel}'
 with urllib.request.urlopen(url,timeout=120) as r:b=r.read()
 p=ROOT/rel.replace('/','_');p.write_bytes(b);manifest.append(dict(source=url,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b)));return pd.read_parquet(p)
tr=fetch('data/train-00000-of-00001.parquet');te=fetch('data/test-00000-of-00001.parquet')
all=pd.concat([tr.assign(part='train'),te.assign(part='test')],ignore_index=True)
all['key']=all.medical_abstract.map(lambda s:hashlib.sha256(re.sub(r'\s+',' ',s.lower()).strip().encode()).hexdigest())
raw_tr=all[all.part=='train'];raw_te=all[all.part=='test']
conf=raw_tr.groupby('key').condition_label.nunique();bad=set(conf[conf>1].index)
tr=raw_tr[~raw_tr.key.isin(bad)].drop_duplicates('key')
unseen=raw_te[~raw_te.key.isin(set(raw_tr.key))]
conf_te=unseen.groupby('key').condition_label.nunique();bad_te=set(conf_te[conf_te>1].index)
te=unseen[~unseen.key.isin(bad_te)].drop_duplicates('key')
model=Pipeline([('tfidf',TfidfVectorizer(stop_words='english',max_features=20000,ngram_range=(1,2),min_df=2,sublinear_tf=True)),('classifier',LinearSVC(C=1,random_state=2433))]);model.fit(tr.medical_abstract,tr.condition_label);pred=model.predict(te.medical_abstract)
joblib.dump(model,ROOT/'cloud_text_model.joblib')
pd.DataFrame(dict(document_hash=te.key,true_label=te.condition_label,predicted_label=pred)).to_csv(ROOT/'cloud_predictions.csv',index=False)
# Process the Part II narrative sources too. Newly fetched versions are recorded separately.
articles=[]
from html.parser import HTMLParser
class Extractor(HTMLParser):
 def __init__(self):super().__init__();self.skip=0;self.parts=[]
 def handle_starttag(self,t,a):
  if t in ['script','style']:self.skip+=1
 def handle_endtag(self,t):
  if t in ['script','style'] and self.skip:self.skip-=1
 def handle_data(self,s):
  if not self.skip and s.strip():self.parts.append(s.strip())
for name,slug in [('risk','risk-factors-type-2-diabetes'),('prevention','preventing-type-2-diabetes')]:
 url='https://www.niddk.nih.gov/health-information/diabetes/overview/'+slug
 try:
  with urllib.request.urlopen(url,timeout=60) as r:raw=r.read()
  parser=Extractor();parser.feed(raw.decode(errors='replace'));text='\n'.join(parser.parts);(ROOT/f'{name}.html').write_bytes(raw);(ROOT/f'{name}.txt').write_text(text)
  articles.append(dict(source=url,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),predicted_label=int(model.predict([text])[0]),usage='General educational document, not patient evidence'))
 except Exception as e:articles.append(dict(source=url,error=type(e).__name__))
metrics=dict(status='COMPLETED',completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),dataset_revision=REVISION,train_rows=len(tr),test_rows=len(te),macro_f1=float(f1_score(te.condition_label,pred,average='macro')),accuracy=float(accuracy_score(te.condition_label,pred)),source_objects=manifest,part2_sources_refetched=articles,scope='Independent cloud retraining on cleaned official training split; local validation study is reported separately')
(ROOT/'cloud_metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics),flush=True)
