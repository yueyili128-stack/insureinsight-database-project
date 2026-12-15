"""Collect genuine source bytes and produce a reproducible, versioned small lake."""
from pathlib import Path
import urllib.request, json, hashlib, csv, io, zipfile, datetime, random, re
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
LAKE=ROOT/'data_lake'; NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()
SOURCES=[
 ('uci891_metadata','https://archive.ics.uci.edu/api/dataset?id=891','raw/uci891_metadata.json','application/json','UCI','Metadata; consult linked original source for dataset license.'),
 ('cdc_indicators','https://archive.ics.uci.edu/static/public/891/data.csv','raw/cdc_indicators.csv','text/csv','UCI / CDC-derived indicators','Source terms recorded in uci891_metadata.json; UCI DOI 10.24432/C53919.'),
 ('early_diabetes','https://archive.ics.uci.edu/static/public/529/early+stage+diabetes+risk+prediction+dataset.zip','raw/early_diabetes.zip','application/zip','UCI','CC BY 4.0; DOI 10.24432/C5VG8H.'),
 ('diabetes_risk_article','https://www.niddk.nih.gov/health-information/diabetes/overview/risk-factors-type-2-diabetes','raw/diabetes_risk_article.html','text/html','NIDDK / NIH','US government health information; retain provenance; no third-party images reused.'),
 ('diabetes_prevention_article','https://www.niddk.nih.gov/health-information/diabetes/overview/preventing-type-2-diabetes','raw/diabetes_prevention_article.html','text/html','NIDDK / NIH','US government health information; retain provenance; no third-party images reused.')]
previous_path=LAKE/'metadata/source_manifest.json'
PREVIOUS={r['key']:r for r in json.loads(previous_path.read_text())} if previous_path.exists() else {}
def fetch(item):
 key,url,rel,mime,publisher,rights=item;p=LAKE/rel;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():
  req=urllib.request.Request(url,headers={'User-Agent':'InsureInsight academic data collection/1.0'})
  with urllib.request.urlopen(req,timeout=90) as r: data=r.read(); final=r.url
  p.write_bytes(data)
 else:
  data=p.read_bytes();final=url
  if key in PREVIOUS:
   assert hashlib.sha256(data).hexdigest()==PREVIOUS[key]['sha256'], 'Cached raw object changed: '+key
   return PREVIOUS[key]
 assert len(data)>100,(key,'empty source')
 return dict(key=key,source_url=url,resolved_url=final,path=rel,mime_type=mime,publisher=publisher,rights=rights,retrieved_at=NOW,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),is_synthetic=False)
def write_csv(path,rows,fields):
 with path.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def main():
 manifest=list(ThreadPoolExecutor(max_workers=5).map(fetch,SOURCES))
 # Metadata, statistics and checks are data-quality outputs, not predictive insights.
 allrows=list(csv.DictReader((LAKE/'raw/cdc_indicators.csv').open()))
 assert len(allrows)==253680
 assert 'Diabetes_binary' in allrows[0]
 sample_indices=sorted(random.Random(2433).sample(range(len(allrows)),5000))
 sampled=[dict(source_row=i+2,**allrows[i]) for i in sample_indices]
 fields=['source_row']+list(allrows[0]);write_csv(LAKE/'curated/cdc_indicators_sample.csv',sampled,fields)
 with zipfile.ZipFile(LAKE/'raw/early_diabetes.zip') as z:
  name=next(n for n in z.namelist() if n.endswith('.csv'));raw=z.read(name)
 rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))));assert len(rows)==520
 (LAKE/'raw/early_diabetes.csv').write_bytes(raw)
 cleaned=[dict(source_row=i+2,**{k.strip().lower().replace(' ','_'):v.strip() for k,v in r.items()}) for i,r in enumerate(rows)]
 write_csv(LAKE/'curated/early_diabetes_clean.csv',cleaned,list(cleaned[0]))
 # Extract text from real HTML with stdlib; retain immutable HTML as source evidence.
 from html.parser import HTMLParser
 class Parser(HTMLParser):
  def __init__(self):super().__init__();self.skip=0;self.text=[]
  def handle_starttag(self,t,a):
   if t in ['script','style']:self.skip+=1
  def handle_endtag(self,t):
   if t in ['script','style'] and self.skip:self.skip-=1
  def handle_data(self,s):
   if not self.skip and s.strip():self.text.append(s.strip())
 for key in ['diabetes_risk_article','diabetes_prevention_article']:
  parser=Parser();parser.feed((LAKE/f'raw/{key}.html').read_text(errors='replace'))
  text='\n'.join(parser.text);assert 'diabetes' in text.lower()
  (LAKE/f'curated/{key}.txt').write_text(text)
 profiles=[]
 for key,source in [('cdc_indicators',allrows),('early_diabetes',rows)]:
  cols=list(source[0]);missing={c:sum(not str(r.get(c,'')).strip() or str(r.get(c,'')).lower() in ['na','nan','?'] for r in source) for c in cols}
  profiles.append(dict(dataset=key,rows=len(source),columns=len(cols),column_names=cols,missing_by_column=missing))
 metadata=LAKE/'metadata';metadata.mkdir(exist_ok=True)
 (metadata/'source_manifest.json').write_text(json.dumps(manifest,indent=2))
 (metadata/'quality_profile.json').write_text(json.dumps(profiles,indent=2))
 (metadata/'collection_status.json').write_text(json.dumps(dict(collected_at=NOW,actual_sources=len(manifest),cdc_rows=len(allrows),cdc_curated_rows=len(sampled),early_diabetes_rows=len(rows),actual_unstructured_documents=2,cloud_status='PENDING_USER_STORAGE_CONFIGURATION',model_training='NOT_PERFORMED_PART_II'),indent=2))
 # Checksum all data objects except manifests (avoid self-referential hashes).
 objects=[]
 for folder in ['raw','curated']:
  for p in sorted((LAKE/folder).glob('*')):
   objects.append(dict(path=p.relative_to(LAKE).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 (metadata/'objects.json').write_text(json.dumps(objects,indent=2))
 print(json.dumps(dict(sources=len(manifest),objects=len(objects),cdc_rows=len(allrows),curated_sample=5000,early_diabetes_rows=520,unstructured_documents=2)))
if __name__=='__main__':main()
