"""Adapt the four-case core to the health-survey workflow."""
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parent
p = ROOT / 'data/model.json'
m = json.loads(p.read_text())
E = m['entities']
def field(name, typ='text', nullable=False):
    return dict(name=name, type=typ, nullable=nullable)
for f in [field('date_of_birth','date',True), field('sex','text',True)]:
    if f['name'] not in [x['name'] for x in E['Customer']['fields']]: E['Customer']['fields'].append(f)
E['Customer']['rules'] += ' PERSON, ORGANIZATION and TRUST are allowed. Birth date and sex are nullable; health surveys require PERSON. Names and birth dates are not identity keys.'
def entity(fields, purpose, rules, alternate_keys=None):
    return dict(group='Customer', fields=[field('id','integer')]+fields, primary_key=['id'], alternate_keys=alternate_keys or [], purpose=purpose, rules=rules)
E['PatientHealthSurvey'] = entity([
    field('customer_id','integer'), field('surveyed_at','timestamp'),
    field('age_at_survey','integer'),field('sex_at_survey'),
    field('smoking_status'),field('alcohol_level'),field('diet_quality'),
    field('exercise_hours','decimal'),field('stress_level'),field('sleep_hours','decimal'),
    field('clinical_note','text',True)
], 'One dated lifestyle survey submitted by an individual customer.',
   'Append each submission; do not overwrite earlier surveys. Age is measured at surveyed_at, not the training date. Exercise means hours per week; sleep means hours per day. Missing or undisclosed categories must be explicit UNKNOWN values. Validate age >= 0, exercise in [0,168] and sleep in [0,24]. Clinical notes are unstructured supporting material; they are not automatically model features or labels.')
E['ChronicDiseaseRecord'] = entity([
    field('customer_id','integer'),field('observed_on','date'),field('condition_code'),
    field('condition_status'),field('source_reference')
], 'A source-backed condition observation for one customer at a particular date.',
   'condition_status is PRESENT, ABSENT or UNKNOWN. ABSENT requires explicit evidence from a defined assessment; missing records are not negative labels. For a target condition, select observations at or before survey time within a documented window. Exclude unknown outcomes; never use later diagnoses as concurrent labels. Health outcomes remain separate from predictions.',
   [['customer_id','condition_code','observed_on','source_reference']])
E['HealthAssessment'] = entity([
    field('survey_id','integer'),field('model_version'),field('model_uri'),
    field('target_condition'),field('feature_schema'),field('probability','decimal'),
    field('risk_tier'),field('thresholds'),field('assessed_at','timestamp')
], 'An immutable model output for one survey and a specified condition.',
   'probability is in [0,1]; its target and thresholds must be stated. model_version and model_uri identify an immutable model artifact and matching preprocessing. Assessment is concurrent condition classification in the proposed workflow, not future disease onset, mortality, or an actuarially justified premium. Reassessment appends a row. In Part II normalize model metadata into ModelVersion and link source documents. No automatic premium change follows from this entity.')
new = [('PatientHealthSurvey','customer_id','Customer'),('ChronicDiseaseRecord','customer_id','Customer'),('HealthAssessment','survey_id','PatientHealthSurvey')]
for child,col,parent in new:
    if not any(r['child']==child and r['columns']==[col] for r in m['relationships']):
        m['relationships'].append(dict(child=child,columns=[col],parent=parent,target=['id'],optional=False,identifying=False))
p.write_text(json.dumps(m,indent=2)+'\n')
print(len(E), 'entities',sum(len(e['fields']) for e in E.values()),'attributes',len(m['relationships']),'FK constraints')
