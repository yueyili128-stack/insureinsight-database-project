"""Produce repeatable example data and real source registrations, without model outputs."""
from pathlib import Path
import json,csv,hashlib,datetime
ROOT=Path(__file__).resolve().parents[1];LAKE=ROOT/'data_lake'
model=json.loads((ROOT/'model/logical_model.json').read_text())
def lit(v):
 if v is None:return 'NULL'
 if isinstance(v,bool):return 'TRUE' if v else 'FALSE'
 if isinstance(v,(int,float)):return str(v)
 if isinstance(v,dict):v=json.dumps(v,separators=(',',':'))
 return "'"+str(v).replace("'","''")+"'"
lines=['BEGIN;','SET search_path TO insureinsight, public;']
def ins(table,rows):
 if not rows:return
 cols=list(rows[0]);lines.append('INSERT INTO "'+table+'" ('+','.join('"'+c+'"' for c in cols)+') VALUES\n'+',\n'.join('('+','.join(lit(r.get(c)) for c in cols)+')' for r in rows)+';')
ins('Company',[dict(id=1,company_code='COL',company_name='Columbus Insurance'),dict(id=2,company_code='NY',company_name='New York Insurance')])
ins('Account',[dict(company_code='COL',account_id=1,account_name='Demo Employer',postal_address='100 Example Street',tax_id=None,status='ACTIVE'),dict(company_code='NY',account_id=1,account_name='Demo Employer',postal_address='100 Example Street',tax_id=None,status='ACTIVE')])
ins('Customer',[dict(id=i,party_type='PERSON',display_name=f'Demo Customer {i:02}',postal_address=None,status='ACTIVE',date_of_birth=f'{1975+i}-06-15',sex='F' if i%2 else 'M') for i in range(1,21)])
ins('Customer',[dict(id=21,party_type='TRUST',display_name='Demo Family Trust',postal_address=None,status='ACTIVE',date_of_birth=None,sex=None)])
ins('Associate',[dict(id=i,associate_name=f'Demo Associate {i}',status='ACTIVE') for i in range(1,4)])
ins('WritingNumber',[dict(id=i,associate_id=i,company_code='COL',writing_number=f'W{i}',issue_date='2020-01-01',status='ACTIVE') for i in range(1,4)])
ins('License',[dict(id=i,associate_id=i,license_state='NY',license_number=f'LIC{i}',line_of_business='LIFE',issue_date='2020-01-01',expiry_date='2027-12-31') for i in range(1,4)])
ins('LicenseWritingNumber',[dict(id=i,license_id=i,writing_number_id=i,effective_start='2020-01-01',effective_end='2028-01-01') for i in range(1,4)])
ins('ManagerContract',[dict(id=i,writing_number_id=i,sit_code='0',role='WRITER',parent_manager_contract_id=None,effective_start='2020-01-01',effective_end=None) for i in range(1,4)])
ins('AccountAssociate',[dict(id=1,account_company_code='COL',account_id=1,manager_contract_id=1,service_role='SERVICING',effective_start='2020-01-01',effective_end=None)])
ins('AccountMember',[dict(id=i,account_company_code='COL',account_id=1,customer_id=i,employment_role='EMPLOYEE',effective_start='2024-01-01',effective_end=None) for i in range(1,21)])
ins('ProductPlan',[dict(id=1,line_of_business='LIFE',series_name='DEMO',plan_code='BASE',plan_name='Demonstration Life Plan')])
ins('ProductRider',[dict(id=1,plan_id=1,rider_code='FAMILY',rider_name='Family Coverage')])
ins('Contract',[dict(id=i,company_code='COL',account_id=1,plan_id=1,origin_membership_id=i,contract_number=f'DEMO-{i:03}',status='ACTIVE',effective_start='2024-01-01',effective_end=None) for i in range(1,21)])
ins('ContractParty',[dict(id=2*i-1,contract_id=i,customer_id=i,party_role='OWNER',effective_start='2024-01-01',effective_end=None) for i in range(1,21)])
ins('ContractParty',[dict(id=2*i,contract_id=i,customer_id=i,party_role='PAYER',effective_start='2024-01-01',effective_end=None) for i in range(1,21)])
ins('ContractBenefit',[dict(id=i,contract_id=i,benefit_code='BASE',benefit_type='BASE',rider_id=None,coverage_amount=100000,effective_start='2024-01-01',effective_end=None) for i in range(1,21)])
ins('BenefitParty',[dict(id=i,benefit_id=i,customer_id=i,party_role='INSURED',beneficiary_class=None,share_percent=None,effective_start='2024-01-01',effective_end=None) for i in range(1,21)])
ins('ContractPremium',[dict(id=i,benefit_id=i,selling_manager_contract_id=1,premium_code='ANNUAL',sale_state='NY',annualized_premium=1000,application_date='2023-12-15',effective_start='2024-01-01',effective_end=None) for i in range(1,21)])
surveys=[]
for i in range(1,21):
 surveys.append(dict(id=i,customer_id=i,surveyed_at='2026-11-16T12:00:00Z',age_at_survey=2026-(1975+i),sex_at_survey='F' if i%2 else 'M',smoking_status='UNKNOWN',alcohol_level='UNKNOWN',diet_quality='UNKNOWN',exercise_hours=None,stress_level='UNKNOWN',sleep_hours=None,bmi=22+i/2,physically_active=bool(i%2),smoked_100_lifetime=None,age_band_code=None))
ins('PatientHealthSurvey',surveys)
ins('ChronicDiseaseRecord',[dict(id=i,customer_id=i,observed_on='2026-11-16',condition_code='DIABETES',condition_status='UNKNOWN',source_reference='SYNTHETIC_DEMO_UNKNOWN_NOT_A_TRAINING_LABEL') for i in range(1,5)])
manifest=json.loads((LAKE/'metadata/source_manifest.json').read_text());objs=json.loads((LAKE/'metadata/objects.json').read_text());srcid={r['key']:i+1 for i,r in enumerate(manifest)}
ins('DataSource',[dict(id=i+1,source_key=r['key'],publisher=r['publisher'],source_url=r['source_url'],rights_statement=r['rights'],data_class='PUBLIC_RESEARCH' if r['key'] in ['cdc_indicators','early_diabetes'] else 'PUBLIC_DOCUMENT' if 'article' in r['key'] else 'METADATA') for i,r in enumerate(manifest)])
ins('IngestionRun',[dict(id=1,started_at=manifest[0]['retrieved_at'],completed_at=manifest[0]['retrieved_at'],status='SUCCEEDED',pipeline_version='collect-v1',error_summary=None)])
ids={o['path']:i+1 for i,o in enumerate(objs)}
objects=[]
for i,o in enumerate(objs):
 path=o['path'];stem=Path(path).stem
 if stem=='uci891_metadata':key='uci891_metadata';parent=None
 elif 'cdc_' in stem:key='cdc_indicators';parent=ids.get('raw/cdc_indicators.csv') if path.startswith('curated/') else None
 elif 'early_diabetes' in stem:key='early_diabetes';parent=ids.get('raw/early_diabetes.csv') if path.startswith('curated/') else ids.get('raw/early_diabetes.zip') if path.endswith('.csv') else None
 else:key=stem;parent=ids.get('raw/'+stem+'.html') if path.endswith('.txt') else None
 ext=Path(path).suffix;mime={'.csv':'text/csv','.zip':'application/zip','.html':'text/html','.txt':'text/plain','.json':'application/json'}[ext]
 objects.append(dict(id=i+1,source_id=srcid[key],run_id=1,object_key=path,layer=path.split('/')[0],mime_type=mime,byte_size=o['bytes'],sha256=o['sha256'],retrieved_at=manifest[0]['retrieved_at'],parent_object_id=parent))
# Parent references use a deferred seed order, not deferred FK constraints.
pending=objects[:];done=set()
while pending:
 ready=[r for r in pending if r['parent_object_id'] is None or r['parent_object_id'] in done]
 assert ready
 ins('LakeObject',ready)
 for r in ready:done.add(r['id']);pending.remove(r)
ins('PlanDocument',[dict(id=i+1,plan_id=1,object_id=ids[f'raw/{key}.html'],document_role='GENERAL_HEALTH_GUIDANCE') for i,key in enumerate(['diabetes_risk_article','diabetes_prevention_article'])])
ins('SurveyDocument',[dict(id=1,survey_id=1,object_id=ids['raw/diabetes_risk_article.html'],document_role='GENERAL_INFORMATION_NOT_PERSONAL_EVIDENCE')])
observations=[]
for filename,scheme,target in [('cdc_indicators_sample.csv','CDC_PREDIABETES_OR_DIABETES','Diabetes_binary'),('early_diabetes_clean.csv','EARLY_DIABETES_CLASS','class')]:
 for row in csv.DictReader((LAKE/'curated'/filename).open()):
  line=int(row.pop('source_row'));label=row.pop(target);row.pop('ID',None)
  observations.append(dict(id=len(observations)+1,object_id=ids['curated/'+filename],source_row=line,target_scheme=scheme,label_raw=label,features=row))
for i in range(0,len(observations),250):ins('ExternalObservation',observations[i:i+250])
# Advance generated sequences after explicit deterministic demo IDs.
for n,e in model['entities'].items():
 col='account_id' if n=='Account' else 'id'
 lines.append('SELECT setval(pg_get_serial_sequence(\'"'+n+'"\',\''+col+'\'), COALESCE((SELECT MAX("'+col+'") FROM "'+n+'"),0)+1, false);')
lines.append('COMMIT;')
(ROOT/'sql/03_demo_and_source_data.sql').write_text('\n'.join(lines)+'\n')
(ROOT/'data_lake/metadata/object_registry.json').write_text(json.dumps(objects,indent=2))
(ROOT/'evidence/seed_summary.json').write_text(json.dumps(dict(synthetic_customers=21,synthetic_surveys=20,external_research_observations=len(observations),real_registered_objects=len(objects),health_assessments=0,trained_models=0,important='External source rows are not Customer IDs; labels retained as source-specific schemes.'),indent=2))
print('Seed generated:',len(observations),'research rows;',len(objects),'lake objects; no predictions.')
