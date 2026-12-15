"""Regenerate the four-case ER diagram. Run: python build.py"""
from settings import ROOT,OUT,WORK
import json,csv,runpy,shutil
model=json.loads((ROOT/'data/model.json').read_text())
(WORK/'model.json').write_text(json.dumps(model,indent=2))
rows=[]
for name,e in model['entities'].items():
 for f in e['fields']:
  refs=[r for r in model['relationships'] if r['child']==name and f['name'] in r['columns']]
  rows.append([e['group'],name,f['name'],f['type'],f['nullable'],'PK' if f['name'] in e['primary_key'] else '', '; '.join('('+','.join(r['columns'])+')->'+r['parent']+'('+','.join(r['target'])+')' for r in refs),'; '.join('('+','.join(k)+')' for k in e['alternate_keys']),e['purpose'],e['rules']])
with (OUT/'Data_Dictionary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Module','Entity','Field','Type','Nullable','Primary key','Foreign key','Alternate keys','Purpose','Rule']);w.writerows(rows)
runpy.run_path(str(ROOT/'render_model.py'),run_name='__main__')
import fitz
with fitz.open(OUT/'ER_Model.pdf') as pdf:
 p=pdf[0];scale=4800/max(p.rect.width,p.rect.height);p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).save(OUT/'ER_Model.png')
print('Complete:',OUT)
