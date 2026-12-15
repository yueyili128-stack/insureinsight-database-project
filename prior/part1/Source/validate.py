"""Validate native XML, keys, geometry and a few simplification-critical fixtures."""
from settings import ROOT,OUT,WORK
import json,sqlite3,csv
from lxml import etree
from pypdf import PdfReader
m=json.loads((WORK/'model.json').read_text());E=m['entities'];R=m['relationships'];N=json.loads((WORK/'nodes.json').read_text());x=etree.parse(str(OUT/'ER_Model.drawio'))
assert len(E)==28 and len(R)==38
assert {e['group'] for e in E.values()}=={'Account','Associate','Contract','Customer'}
assert len(x.xpath('/mxfile/diagram'))==1
assert len(x.xpath('//mxCell[@edge="1"]'))==38
assert len(x.xpath('//mxCell[contains(@id,"_field_")]'))==200
for label in ['Account','Associate','Contract','Customer']:assert len(x.xpath('//mxCell[@id="panel_'+label+'"]'))==1
for name in E:assert len(x.xpath('//mxCell[@id="'+name+'"]'))==1
for i,(a,v) in enumerate(N.items()):
 for b,w in list(N.items())[i+1:]:assert v['x']+v['w']<=w['x'] or w['x']+w['w']<=v['x'] or v['y']+v['h']<=w['y'] or w['y']+w['h']<=v['y'],(a,b)
l=json.loads((WORK/'layout.json').read_text());GH=float(l['bb'].split(',')[-1]);segments=0
for ed in l['edges']:
 pts=[(xx+50,GH-yy+185) for xx,yy in ed['_draw_'][0]['points']]
 for p,q in zip(pts,pts[1:]):
  for n,v in N.items():
   x0,x1,y0,y1=v['x']+.01,v['x']+v['w']-.01,v['y']+.01,v['y']+v['h']-.01
   if abs(p[0]-q[0])<.001:assert not(x0<p[0]<x1 and max(min(p[1],q[1]),y0)<min(max(p[1],q[1]),y1)),(ed['id'],n)
   elif abs(p[1]-q[1])<.001:assert not(y0<p[1]<y1 and max(min(p[0],q[0]),x0)<min(max(p[0],q[0]),x1)),(ed['id'],n)
  segments+=1
pdf=PdfReader(OUT/'ER_Model.pdf');assert len(pdf.pages)==1;assert all(n in pdf.pages[0].extract_text() for n in E)
c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');q=lambda s:'"'+s+'"'
for name,e in E.items():
 fields=[q(f['name'])+' '+{'text':'TEXT','integer':'INTEGER','decimal':'REAL','date':'TEXT','timestamp':'TEXT','boolean':'INTEGER'}[f['type']]+(' NOT NULL' if not f['nullable'] else '') for f in e['fields']]
 fields+=['PRIMARY KEY('+','.join(map(q,e['primary_key']))+')']
 fields+=['UNIQUE('+','.join(map(q,k))+')' for k in e['alternate_keys']]
 fields+=['FOREIGN KEY('+','.join(map(q,r['columns']))+') REFERENCES '+q(r['parent'])+'('+','.join(map(q,r['target']))+')' for r in R if r['child']==name]
 c.execute('CREATE TABLE '+q(name)+'('+','.join(fields)+')')
def ins(name,data):
 row={f['name']:None if f['nullable'] else 0 if f['type'] in ['integer','decimal','boolean'] else '2026-01-01' if f['type'] in ['date','timestamp'] else '' for f in E[name]['fields']};row.update(data)
 c.execute('INSERT INTO '+q(name)+'('+','.join(map(q,row))+') VALUES('+','.join('?' for _ in row)+')',list(row.values()))
def rejects(name,data):
 try:ins(name,data)
 except sqlite3.IntegrityError:return
 raise AssertionError('Expected rejection: '+name)
ins('Account',dict(company_code='COL',account_id=1,account_name='XYZ',postal_address='123 Main, Albany NY 12345'))
ins('Account',dict(company_code='NY',account_id=1,account_name='XYZ',postal_address='123 Main, Albany NY 12345'))
rejects('Account',dict(company_code='COL',account_id=2,account_name='XYZ',postal_address='123 Main, Albany NY 12345'))
ins('Account',dict(company_code='COL',account_id=2,account_name='Gary',postal_address='Elsewhere'))
ins('Customer',dict(id=1,party_type='PERSON',display_name='Shannon'))
ins('AccountMember',dict(id=1,account_company_code='COL',account_id=2,customer_id=1))
rejects('AccountMember',dict(id=2,account_company_code='NY',account_id=2,customer_id=1))
ins('Associate',dict(id=1,associate_name='Keith'));ins('Associate',dict(id=2,associate_name='Cliff'));ins('Associate',dict(id=3,associate_name='Jim'))
for i in [1,2,3]:ins('WritingNumber',dict(id=i,associate_id=i,company_code='COL',writing_number='W'+str(i)))
for i in [2,3]:ins('ManagerContract',dict(id=i,writing_number_id=i,sit_code='0'))
ins('ManagerContract',dict(id=1,writing_number_id=1,sit_code='0',parent_manager_contract_id=2))
ins('ManagerContract',dict(id=4,writing_number_id=1,sit_code='A',parent_manager_contract_id=3))
ins('License',dict(id=1,writing_number_id=1,license_state='AL',license_number='L1',line_of_business='LIFE'))
ins('ProductPlan',dict(id=1,line_of_business='LIFE',series_name='S',plan_code='P',plan_name='Life'))
ins('Contract',dict(id=1,company_code='COL',account_id=None,plan_id=1,contract_number='C1'))
ins('ContractBenefit',dict(id=1,contract_id=1,benefit_code='BASE',benefit_type='BASE'))
ins('ContractPremium',dict(id=1,benefit_id=1,selling_manager_contract_id=4,premium_code='P1',sale_state='AL',annualized_premium=100))
ins('Commission',dict(id=1,premium_id=1,manager_contract_id=3,allocation_role='UPLINE',commission_amount=10))
ins('ProductionCredit',dict(id=1,premium_id=1,credited_associate_id=2,credit_level='DSC',geographic_unit='GA-D1',parent_geographic_unit='GA-R1',credit_amount=100))
assert c.execute('SELECT a.associate_name FROM Commission c JOIN ManagerContract m ON c.manager_contract_id=m.id JOIN WritingNumber w ON m.writing_number_id=w.id JOIN Associate a ON w.associate_id=a.id').fetchone()[0]=='Jim'
assert c.execute('SELECT a.associate_name,p.geographic_unit FROM ProductionCredit p JOIN Associate a ON p.credited_associate_id=a.id').fetchone()==('Cliff','GA-D1')
ins('PatientHealthSurvey',dict(id=1,customer_id=1,age_at_survey=40,exercise_hours=3,sleep_hours=7))
ins('PatientHealthSurvey',dict(id=2,customer_id=1,age_at_survey=41,exercise_hours=4,sleep_hours=8))
ins('ChronicDiseaseRecord',dict(id=1,customer_id=1,condition_code='DIABETES',condition_status='ABSENT',source_reference='explicit observation'))
ins('HealthAssessment',dict(id=1,survey_id=1,model_version='demo-v1',model_uri='model-v1.joblib',probability=.2))
ins('HealthAssessment',dict(id=2,survey_id=1,model_version='demo-v2',model_uri='model-v2.joblib',probability=.3))
rejects('HealthAssessment',dict(id=3,survey_id=999))
assert c.execute('SELECT COUNT(*) FROM HealthAssessment WHERE survey_id=1').fetchone()[0]==2
assert c.execute('SELECT COUNT(*) FROM PatientHealthSurvey WHERE customer_id=1').fetchone()[0]==2
assert not c.execute('PRAGMA foreign_key_check').fetchall()
print(f'PASS: four modules; 28 entities; 200 attributes; 38 FK constraints; {segments} connector segments avoid entity interiors; one PDF page; all keys and FKs compile; composite account identity and independent commission/geographic-credit fixtures pass. Application-level temporal, hierarchy consistency and legal-license synchronization rules remain documented obligations.')
