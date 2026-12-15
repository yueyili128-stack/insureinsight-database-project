"""Conservative multi-label routing baseline and local document retrieval.
This supplement does not replace the trained medical-abstract classifier.
Rules and authored fixtures demonstrate integration, not external validity.
"""
from pathlib import Path
import json,re
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
ROOT=Path(__file__).resolve().parents[1]
RULES={
 'diabetes_prevention':['diabetes','prediabetes','blood sugar','glucose'],
 'physical_activity':['physical activity','exercise','walking','workout'],
 'weight_management':['weight','bmi','obesity','body mass'],
 'smoking_cessation':['smoking','smoker','tobacco','cigarette','quit smoking'],
 'insurance_information':['premium','coverage','policy','insurance','quote','beneficiary']}
def route(text):
 text=re.sub(r'\s+',' ',text.casefold())
 labels=[topic for topic,terms in RULES.items() if any(re.search(r'\b'+re.escape(term)+r'\b',text) for term in terms)]
 return dict(topics=labels,status='PENDING_REVIEW' if labels else 'UNCLASSIFIED',rule_version='business-routing-v1',affects_price=False)
def retrieve(query,documents,limit=3):
 if not query.strip():return []
 vector=TfidfVectorizer(stop_words='english',ngram_range=(1,2));matrix=vector.fit_transform([d['title']+' '+d['text'] for d in documents]);scores=cosine_similarity(vector.transform([query]),matrix)[0]
 return [dict(document_id=documents[i]['id'],title=documents[i]['title'],source=documents[i]['source'],is_synthetic=documents[i]['is_synthetic'],similarity=float(scores[i]),excerpt=documents[i]['text'][:280],review_status='PENDING_REVIEW',affects_price=False) for i in scores.argsort()[::-1][:limit] if scores[i]>0]
def main():
 documents=json.loads((ROOT/'data/business_documents.json').read_text());cases=json.loads((ROOT/'data/business_routing_cases.json').read_text());out=[]
 for case in cases:
  result=route(case['text']);out.append(dict(**case,predicted_topics=result['topics'],passed=set(result['topics'])==set(case['expected_topics']),status=result['status']))
 (ROOT/'results/business_routing_validation.json').write_text(json.dumps(dict(method='Deterministic lexical baseline; rules and fixtures authored together; not held-out ML evaluation',cases=len(out),passed=sum(x['passed'] for x in out),results=out),indent=2))
 actual=[]
 for path in sorted((ROOT/'data/curated').glob('*article.txt')):actual.append(dict(object_key='curated/'+path.name,**route(path.read_text())))
 (ROOT/'results/business_article_routing.json').write_text(json.dumps(actual,indent=2))
 examples=[dict(query=q,results=retrieve(q,documents)) for q in ['diabetes prevention physical activity','monthly premium coverage','quit smoking']]
 (ROOT/'results/business_retrieval_examples.json').write_text(json.dumps(examples,indent=2))
 print(json.dumps(dict(routing_cases=len(out),passed=sum(x['passed'] for x in out),documents=len(documents))))
if __name__=='__main__':main()
