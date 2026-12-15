"""Generate a PostgreSQL logical schema by refining the delivered Part I model."""
from pathlib import Path
import json,csv,copy
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'model/part1_model.json'
m=json.loads(BASE.read_text());E=m['entities'];R=m['relationships']
(ROOT/'model/part1_model.json').write_text(json.dumps(m,indent=2)+'\n')
def f(name,typ='text',nullable=False):return dict(name=name,type=typ,nullable=nullable)
def add(name,group,fields,purpose,rules='',keys=None):
 E[name]=dict(group=group,fields=[f('id','integer')]+fields,primary_key=['id'],alternate_keys=keys or [],purpose=purpose,rules=rules,checks=[])
def link(child,cols,parent,targets=None,optional=False):
 if isinstance(cols,str):cols=[cols]
 R.append(dict(child=child,columns=cols,parent=parent,target=targets or ['id'],optional=optional,identifying=False))
def remove_fields(name,fields):
 E[name]['fields']=[x for x in E[name]['fields'] if x['name'] not in fields]
 E[name]['alternate_keys']=[k for k in E[name]['alternate_keys'] if not set(k)&set(fields)]
def drop_links(child,columns):
 R[:]=[r for r in R if not(r['child']==child and set(r['columns'])&set(columns))]
for e in E.values():e['checks']=[]
add('Company','Account',[f('company_code'),f('company_name')],'CompanyCode namespace for account and writing identities.','CompanyCode values identify legal company scopes, not ETL source systems.',[['company_code']])
for n,col in [('Account','company_code'),('WritingNumber','company_code'),('Contract','company_code')]:link(n,col,'Company',['company_code'])
# Legal license facts and writing-number authorization have different dependencies.
remove_fields('License',['writing_number_id']);drop_links('License',['writing_number_id'])
E['License']['fields'].insert(1,f('associate_id','integer'));link('License','associate_id','Associate')
E['License']['alternate_keys']=[['associate_id','license_state','license_number','line_of_business','issue_date']]
E['License']['rules']='One state/product license version belongs to an Associate. Store legal facts once. Authorization must link a writing number of the same Associate and lie within the legal validity interval.'
add('LicenseWritingNumber','Associate',[f('license_id','integer'),f('writing_number_id','integer'),f('effective_start','date'),f('effective_end','date',True)],'Dated M:N license-to-writing-number authorization.','Validate matching Associate and legal validity in a transaction.',[['license_id','writing_number_id','effective_start']])
link('LicenseWritingNumber','license_id','License');link('LicenseWritingNumber','writing_number_id','WritingNumber')
add('GeographicNode','Associate',[f('node_code'),f('node_name'),f('node_type'),f('parent_node_id','integer',True)],'Stable geographic reporting unit.','Parent links must be acyclic. Reorganization creates new unit identities so historic assignments retain the old hierarchy.',[['node_code']])
link('GeographicNode','parent_node_id','GeographicNode',optional=True)
add('GeographicPosition','Associate',[f('associate_id','integer'),f('geographic_node_id','integer'),f('position_role'),f('effective_start','date'),f('effective_end','date',True)],'One dated associate position in the independent production hierarchy.','New versions retain old positions; no automatic link to side-deal commission chains.',[['associate_id','geographic_node_id','position_role','effective_start']])
link('GeographicPosition','associate_id','Associate');link('GeographicPosition','geographic_node_id','GeographicNode')
drop_links('ProductionCredit',['credited_associate_id']);remove_fields('ProductionCredit',['credited_associate_id','credit_level','geographic_unit','parent_geographic_unit'])
E['ProductionCredit']['fields'].insert(2,f('geographic_position_id','integer'));link('ProductionCredit','geographic_position_id','GeographicPosition')
E['ProductionCredit']['rules']='One premium credit allocation references a dated geographic position; geography is independent of the commission SitCode. Preserve prior assignments and allocations.'
add('ProductRider','Contract',[f('plan_id','integer'),f('rider_code'),f('rider_name')],'Rider offered under a product plan.','A benefit rider must belong to the same plan as its contract.',[['plan_id','rider_code']])
link('ProductRider','plan_id','ProductPlan')
remove_fields('ContractBenefit',['rider_name']);E['ContractBenefit']['fields'].insert(4,f('rider_id','integer',True));link('ContractBenefit','rider_id','ProductRider',optional=True)
add('ModelVersion','Customer',[f('model_name'),f('version_tag'),f('target_definition'),f('feature_schema','json'),f('thresholds','json'),f('artifact_object_id','integer',True),f('training_manifest','text',True),f('created_at','timestamp'),f('status')],'Immutable model and preprocessing metadata for future assessments.','No trained model is published in Part II. READY requires a registered immutable artifact; thresholds and target are versioned.',[['model_name','version_tag']])
remove_fields('HealthAssessment',['model_version','model_uri','target_condition','feature_schema','thresholds'])
E['HealthAssessment']['fields'].insert(2,f('model_version_id','integer'));link('HealthAssessment','model_version_id','ModelVersion')
E['HealthAssessment']['rules']='Append immutable outputs for a survey and model version. Probability in [0,1]; tier must use the referenced target and thresholds. Outputs are not diagnoses, future incidence or automatic insurance pricing.'
# Integration metadata joins file-based data with operational customer/policy identities.
add('DataSource','Integration',[f('source_key'),f('publisher'),f('source_url'),f('rights_statement'),f('data_class')],'Dataset or document source, license and semantic identity.','Keep public research datasets separate from synthetic operational customers.',[['source_key']])
add('IngestionRun','Integration',[f('started_at','timestamp'),f('completed_at','timestamp',True),f('status'),f('pipeline_version'),f('error_summary','text',True)],'One auditable ingestion execution.','A run can complete only after checksum and schema validation; invalid objects are quarantined.')
add('LakeObject','Integration',[f('source_id','integer'),f('run_id','integer'),f('object_key'),f('layer'),f('mime_type'),f('byte_size','integer'),f('sha256'),f('retrieved_at','timestamp'),f('parent_object_id','integer',True)],'Immutable raw or derived object registered in the data lake.','Cloud location is deployment configuration, not embedded credentials. object_key is a safe relative key; derive object location from deployment metadata. Same content may retain separate source/object identities.',[['object_key','sha256']])
link('LakeObject','source_id','DataSource');link('LakeObject','run_id','IngestionRun');link('LakeObject','parent_object_id','LakeObject',optional=True)
link('ModelVersion','artifact_object_id','LakeObject',optional=True)
add('PlanDocument','Integration',[f('plan_id','integer'),f('object_id','integer'),f('document_role')],'M:N link from product plans to public knowledge documents.','A shared knowledge document is not evidence of an individual diagnosis.',[['plan_id','object_id','document_role']])
link('PlanDocument','plan_id','ProductPlan');link('PlanDocument','object_id','LakeObject')
add('SurveyDocument','Integration',[f('survey_id','integer'),f('object_id','integer'),f('document_role')],'M:N link from operational survey snapshots to supporting documents.','Only authorized documents may be linked to a customer survey. Public guidance is supporting knowledge, not a personal medical record.',[['survey_id','object_id','document_role']])
link('SurveyDocument','survey_id','PatientHealthSurvey');link('SurveyDocument','object_id','LakeObject')
add('ExternalObservation','Integration',[f('object_id','integer'),f('source_row','integer'),f('target_scheme'),f('label_raw'),f('features','json')],'Research observation addressed by source object and row, without fabricated customer identity.','JSONB is a source-specific staging payload, not an EAV replacement for operational insurance tables. Do not pool incompatible label schemes or manufacture links to customers.',[['object_id','source_row']])
link('ExternalObservation','object_id','LakeObject')
# Keep clinical text in a registered document rather than repeated inline payloads.
remove_fields('PatientHealthSurvey',['clinical_note'])
E['PatientHealthSurvey']['fields'] += [f('bmi','decimal',True),f('physically_active','boolean',True),f('smoked_100_lifetime','boolean',True),f('age_band_code','integer',True)]
for field in E['PatientHealthSurvey']['fields']:
 if field['name'] in ['age_at_survey','exercise_hours','sleep_hours']:field['nullable']=True
E['PatientHealthSurvey']['rules']='One PERSON survey snapshot. Age may be exact or source-coded band, never a fabricated midpoint. Current smoking is distinct from lifetime 100-cigarette history; activity indicator is distinct from weekly hours. Unknown quantities stay NULL; health narratives are SurveyDocument objects. No survey overwrite.'
# Add version keys to avoid surrogate-PK-only duplicate relationship rows.
for name,keys in {
 'AccountBilling':[['account_company_code','account_id','billing_account_id','line_of_business','employee_class','effective_start']],
 'AccountRelation':[['child_company_code','child_account_id','master_company_code','master_account_id','relationship_type','effective_start']],
 'AccountMember':[['account_company_code','account_id','customer_id','effective_start']],
 'AccountAssociate':[['account_company_code','account_id','manager_contract_id','service_role','effective_start']],
 'CustomerRelation':[['from_customer_id','to_customer_id','relationship_type','effective_start']],
 'AssociateRelation':[['from_associate_id','to_associate_id','relationship_type','effective_start']],
 'ContractParty':[['contract_id','customer_id','party_role','effective_start']],
 'BenefitParty':[['benefit_id','customer_id','party_role','effective_start']]
}.items():E[name]['alternate_keys']=keys
for n,e in E.items():
 names={x['name'] for x in e['fields']}
 if {'effective_start','effective_end'}<=names:e['checks'].append('effective_end IS NULL OR effective_end > effective_start')
 if n=='AccountRelation':e['checks'].append('(child_company_code, child_account_id) <> (master_company_code, master_account_id)')
 if n in ['CustomerRelation','AssociateRelation']:
  root='customer' if n=='CustomerRelation' else 'associate';e['checks'].append(f'from_{root}_id <> to_{root}_id')
checks={
 'Customer':["party_type IN ('PERSON','ORGANIZATION','TRUST')"],
 'License':['expiry_date >= issue_date'],
 'GeographicNode':['parent_node_id IS NULL OR parent_node_id <> id'],
 'ManagerContract':['parent_manager_contract_id IS NULL OR parent_manager_contract_id <> id'],
 'PatientHealthSurvey':['age_at_survey IS NULL OR age_at_survey BETWEEN 0 AND 120','age_band_code IS NULL OR age_band_code BETWEEN 1 AND 13','NOT (age_at_survey IS NOT NULL AND age_band_code IS NOT NULL)','exercise_hours IS NULL OR exercise_hours BETWEEN 0 AND 168','sleep_hours IS NULL OR sleep_hours BETWEEN 0 AND 24','bmi IS NULL OR bmi > 0'],
 'ChronicDiseaseRecord':["condition_status IN ('PRESENT','ABSENT','UNKNOWN')"],
 'HealthAssessment':['probability BETWEEN 0 AND 1'],
 'Commission':['commission_rate BETWEEN 0 AND 1','commission_amount >= 0'],
 'ContractPremium':['annualized_premium >= 0'],
 'BenefitParty':['share_percent IS NULL OR share_percent BETWEEN 0 AND 100'],
 'CommissionInheritance':['share_percent > 0 AND share_percent <= 100'],
 'ModelVersion':["status IN ('PLANNED','READY','RETIRED')","status <> 'READY' OR artifact_object_id IS NOT NULL"],
 'IngestionRun':["status IN ('RUNNING','SUCCEEDED','FAILED')",'completed_at IS NULL OR completed_at >= started_at'],
 'LakeObject':["layer IN ('raw','curated','model')",'byte_size >= 0',"sha256 ~ '^[0-9a-f]{64}$'","object_key !~ '(^/|(^|/)\\.\\.(/|$))'"],
 'ExternalObservation':['source_row >= 2',"target_scheme IN ('CDC_PREDIABETES_OR_DIABETES','EARLY_DIABETES_CLASS')"]}
for n,checks_ in checks.items():E[n]['checks']+=checks_
for r in R:r['identifying']=set(r['columns']) <= set(E[r['child']]['primary_key'])
(ROOT/'model/logical_model.json').write_text(json.dumps(m,indent=2)+'\n')
# Fully specified PostgreSQL types and constraints; create all tables before FKs.
def q(s):return '"'+s+'"'
typ={'text':'TEXT','integer':'BIGINT','decimal':'NUMERIC(18,6)','date':'DATE','timestamp':'TIMESTAMPTZ','boolean':'BOOLEAN','json':'JSONB'}
sql=['-- InsureInsight Part II | PostgreSQL 16+ | run in an empty insureinsight schema.','BEGIN;','CREATE SCHEMA IF NOT EXISTS insureinsight;','SET search_path TO insureinsight, public;']
dictionary=[];relations=[]
for n,e in E.items():
 cols=[]
 for x in e['fields']:
  dtype=typ[x['type']];identity=' GENERATED BY DEFAULT AS IDENTITY' if x['name']=='id' or (n=='Account' and x['name']=='account_id') else ''
  cols.append(q(x['name'])+' '+dtype+identity+(' NOT NULL' if not x['nullable'] else ''))
  refs=[r for r in R if r['child']==n and x['name'] in r['columns']]
  dictionary.append([e['group'],n,x['name'],dtype,x['nullable'],x['name'] in e['primary_key'],'; '.join('('+','.join(r['columns'])+')->'+r['parent']+'('+','.join(r['target'])+')' for r in refs),e['purpose'],e['rules']])
 cols.append('PRIMARY KEY ('+', '.join(map(q,e['primary_key']))+')')
 for k in e['alternate_keys']:cols.append('UNIQUE ('+', '.join(map(q,k))+')')
 for i,ck in enumerate(e['checks']):cols.append('CONSTRAINT '+q('ck_'+n.lower()+'_'+str(i))+' CHECK ('+ck+')')
 sql.append('CREATE TABLE '+q(n)+' (\n  '+',\n  '.join(cols)+'\n);')
for i,r in enumerate(R):
 sql.append('ALTER TABLE '+q(r['child'])+' ADD CONSTRAINT '+q('fk_'+str(i)+'_'+r['child'].lower())+' FOREIGN KEY ('+', '.join(map(q,r['columns']))+') REFERENCES '+q(r['parent'])+' ('+', '.join(map(q,r['target']))+') ON DELETE RESTRICT;')
 relations.append([r['parent'],r['child'],','.join(r['columns']),','.join(r['target']),'0..1' if r['optional'] else '1','0..*'])
sql+=['CREATE UNIQUE INDEX ux_account_normalized_identity ON "Account" (company_code, lower(regexp_replace(btrim(account_name), \'\\s+\', \' \', \'g\')), lower(regexp_replace(btrim(postal_address), \'\\s+\', \' \', \'g\')));','COMMIT;']
(ROOT/'sql/01_logical_schema.sql').write_text('\n\n'.join(sql)+'\n')
with (ROOT/'model/Data_Dictionary.csv').open('w',newline='') as out:
 w=csv.writer(out);w.writerow(['Module','Table','Column','PostgreSQL type','Nullable','PK','FK group','Purpose','Business rule']);w.writerows(dictionary)
with (ROOT/'model/Relationships.csv').open('w',newline='') as out:
 w=csv.writer(out);w.writerow(['Parent','Child','FK columns','Referenced columns','Parents per child','Children per parent']);w.writerows(relations)
summary=dict(tables=len(E),columns=len(dictionary),foreign_keys=len(R),checks=sum(len(e['checks']) for e in E.values()),target='PostgreSQL 16+',base_part1_entities=28)
(ROOT/'model/model_summary.json').write_text(json.dumps(summary,indent=2))
print(summary)
