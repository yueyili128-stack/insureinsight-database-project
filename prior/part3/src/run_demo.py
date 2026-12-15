"""Verify the compact delivery and reproduce its actual inference-to-price example."""
from pathlib import Path
import json,hashlib
from decimal import Decimal,ROUND_HALF_UP
import joblib,pandas as pd
from pricing_demo import quote
from business_text import route,retrieve
ROOT=Path(__file__).resolve().parents[1]
def main():
 sources=json.loads((ROOT/'data/Sources.json').read_text())
 for item in sources['objects']:
  assert hashlib.sha256((ROOT/item['path']).read_bytes()).hexdigest()==item['sha256'],item['path']
 evidence=json.loads((ROOT/'results/Evaluation.json').read_text());trace=json.loads((ROOT/'results/end_to_end_trace.json').read_text());features=evidence['results/health_metrics.json']['features'];model=joblib.load(ROOT/'models/health_classifier.joblib');score=float(model.predict_proba(pd.DataFrame([trace['input_features']])[features])[0,1]);proposal=quote(score)
 assert Decimal(str(score)).quantize(Decimal('.000001'),ROUND_HALF_UP)==Decimal(trace['database_trace']['model_score'])
 assert Decimal(proposal['suggested_premium'])==Decimal(trace['database_trace']['suggested_premium'])
 assert proposal['rule_version']==trace['database_trace']['rule_version']
 cases=json.loads((ROOT/'data/business_routing_cases.json').read_text());passed=sum(set(route(case['text'])['topics'])==set(case['expected_topics']) for case in cases);assert passed==len(cases)==20
 document=(ROOT/'data/curated/diabetes_prevention_article.txt').read_text();label=int(joblib.load(ROOT/'models/text_classifier.joblib').predict([document])[0]);docs=json.loads((ROOT/'data/business_documents.json').read_text());search=retrieve('physical activity diabetes prevention',docs)
 result=dict(status='PASS',source_and_model_hashes_verified=len(sources['objects']),health_input=trace['input_features'],score=score,quote=proposal,stored_synthetic_review=trace['database_trace']['review_decision'],business_contract_cases_passed=passed,article_topic_label=label,retrieval_examples=search,scope='Compact inference check; historical database and 26-test evidence remain recorded in Evaluation.json, not rerun here')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
