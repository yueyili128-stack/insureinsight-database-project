"""Validate delivered diagram geometry, model references and immutable source hashes."""
from pathlib import Path
import json,hashlib,csv
from lxml import etree
import fitz
ROOT=Path(__file__).resolve().parents[1]
m=json.loads((ROOT/'model/logical_model.json').read_text());E=m['entities'];R=m['relationships']
x=etree.parse(str(ROOT/'model/Logical_Model.drawio'))
assert len(E)==40 and len(R)==58
assert len(x.xpath('//mxCell[@edge="1"]'))==58
assert len(x.xpath('//mxCell[contains(@id,"_field_")]'))==265
for r in R:
 child={f['name']:f for f in E[r['child']]['fields']};parent={f['name']:f for f in E[r['parent']]['fields']}
 assert all(c in child for c in r['columns']) and all(c in parent for c in r['target'])
 assert all(child[c]['type']==parent[p]['type'] for c,p in zip(r['columns'],r['target']))
 assert r['optional']==any(child[c]['nullable'] for c in r['columns'])
N=json.loads((ROOT/'work/nodes.json').read_text());layout=json.loads((ROOT/'work/layout.json').read_text())
for i,(a,v) in enumerate(N.items()):
 for b,w in list(N.items())[i+1:]:
  assert v['x']+v['w']<=w['x'] or w['x']+w['w']<=v['x'] or v['y']+v['h']<=w['y'] or w['y']+w['h']<=v['y'],(a,b)
GH=float(layout['bb'].split(',')[-1]);segments=0
for e in layout['edges']:
 pts=[(xx+50,GH-yy+185) for xx,yy in e['_draw_'][0]['points']]
 for p,q in zip(pts,pts[1:]):
  for n,v in N.items():
   x0,x1,y0,y1=v['x']+.01,v['x']+v['w']-.01,v['y']+.01,v['y']+v['h']-.01
   if abs(p[0]-q[0])<.001:assert not(x0<p[0]<x1 and max(min(p[1],q[1]),y0)<min(max(p[1],q[1]),y1)),(e['id'],n)
   elif abs(p[1]-q[1])<.001:assert not(y0<p[1]<y1 and max(min(p[0],q[0]),x0)<min(max(p[0],q[0]),x1)),(e['id'],n)
  segments+=1
with fitz.open(ROOT/'model/Logical_Model.pdf') as pdf:
 assert len(pdf)==1
 text=pdf[0].get_text();assert '40 tables' in text and all(n in text for n in E)
objects=json.loads((ROOT/'data_lake/metadata/objects.json').read_text())
for o in objects:
 p=ROOT/'data_lake'/o['path'];assert p.stat().st_size==o['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==o['sha256']
with (ROOT/'data_lake/metadata/field_mapping.csv').open() as f:
 rows=list(csv.reader(f));assert all(len(r)==5 for r in rows)
result=dict(status='PASS',tables=40,attributes=265,fk_edges=58,connector_segments_clear=segments,source_objects_verified=len(objects),schema_source='model/logical_model.json')
(ROOT/'evidence/file_validation.json').write_text(json.dumps(result,indent=2));print(result)
