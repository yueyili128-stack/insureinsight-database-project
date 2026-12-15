"""Train two independent tasks without fitting preprocessing on held-out data."""
from pathlib import Path
import json,hashlib,re,time
import numpy as np,pandas as pd,joblib
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split,GroupShuffleSplit
from sklearn.metrics import classification_report,confusion_matrix,ConfusionMatrixDisplay,roc_auc_score,brier_score_loss,f1_score,accuracy_score,average_precision_score
ROOT=Path(__file__).resolve().parents[1];SEED=2433
FEATURES=['BMI','PhysActivity','Smoker','Age']
def dump(name,v):(ROOT/'results'/name).write_text(json.dumps(v,indent=2))
def scores(y,p,prob=None):
 out=dict(accuracy=float(accuracy_score(y,p)),macro_f1=float(f1_score(y,p,average='macro')),classification_report=classification_report(y,p,output_dict=True,zero_division=0))
 if prob is not None:out.update(roc_auc=float(roc_auc_score(y,prob)),average_precision=float(average_precision_score(y,prob)),brier_score=float(brier_score_loss(y,prob)))
 return out
def train_text():
 labels=pd.read_parquet(ROOT/'data/raw/medical_labels_train-00000-of-00001.parquet');names=dict(zip(labels.condition_label,labels.condition_name));dump('text_labels.json',{str(k):v for k,v in names.items()})
 frames=[]
 for split in ['train','test']:
  d=pd.read_parquet(ROOT/f'data/raw/medical_data_{split}-00000-of-00001.parquet');d['original_split']=split;d['source_row']=np.arange(len(d));frames.append(d)
 d=pd.concat(frames,ignore_index=True);d['normalized']=d.medical_abstract.map(lambda x:re.sub(r'\s+',' ',x.lower()).strip());d['document_hash']=d.normalized.map(lambda x:hashlib.sha256(x.encode()).hexdigest())
 before=len(d);raw_train=d[d.original_split=='train'].copy();raw_test=d[d.original_split=='test'].copy()
 train_conf=raw_train.groupby('document_hash').condition_label.nunique();bad_train=set(train_conf[train_conf>1].index)
 rest=raw_train[~raw_train.document_hash.isin(bad_train)].drop_duplicates('document_hash').copy()
 # Test labels never decide which training documents to retain.
 unseen=raw_test[~raw_test.document_hash.isin(set(raw_train.document_hash))].copy()
 test_conf=unseen.groupby('document_hash').condition_label.nunique();bad_test=set(test_conf[test_conf>1].index)
 test=unseen[~unseen.document_hash.isin(bad_test)].drop_duplicates('document_hash').copy();d=pd.concat([rest,test])
 quality=dict(original_text_rows=before,source_train_rows=len(raw_train),source_test_rows=len(raw_test),train_multilabel_groups=len(bad_train),train_rows_removed_for_ambiguity=int(raw_train.document_hash.isin(bad_train).sum()),test_rows_removed_for_train_overlap=len(raw_test)-len(unseen),test_multilabel_groups=len(bad_test),test_rows_removed_for_ambiguity=int(unseen.document_hash.isin(bad_test).sum()),retained_rows=len(d),policy='Training cleaning uses training labels only; exclude test documents present anywhere in raw training; filter test-internal multi-label ambiguity independently')
 (ROOT/'data/quality_report.json').write_text(json.dumps(quality,indent=2))
 tr,va=train_test_split(rest,test_size=.2,random_state=SEED,stratify=rest.condition_label)
 manifest=pd.concat([x.assign(split=n) for n,x in [('train',tr),('validation',va),('test',test)]])
 manifest[['document_hash','source_row','original_split','condition_label','split']].to_csv(ROOT/'data/text_split_manifest.csv',index=False)
 manifest.drop(columns='normalized').to_csv(ROOT/'data/curated/text_corpus.csv',index=False)
 assert not(set(tr.document_hash)&set(test.document_hash))
 results={};models={}
 for n,clf in [('logistic_regression',LogisticRegression(max_iter=300,C=2,random_state=SEED)),('linear_svm',LinearSVC(C=1,random_state=SEED))]:
  pipe=Pipeline([('tfidf',TfidfVectorizer(stop_words='english',max_features=20000,ngram_range=(1,2),min_df=2,sublinear_tf=True)),('classifier',clf)])
  start=time.perf_counter();pipe.fit(tr.medical_abstract,tr.condition_label);results[n]=dict(validation=scores(va.condition_label,pipe.predict(va.medical_abstract)),training_seconds=time.perf_counter()-start);models[n]=pipe;print('TEXT TRAINED',n,flush=True)
 winner=max(results,key=lambda n:results[n]['validation']['macro_f1']);pipe=models[winner];pred=pipe.predict(test.medical_abstract)
 # Test is evaluated after the validation-based selection is fixed; no test-based tuning.
 result=dict(task='Medical abstract topic classification',selected=winner,candidates=results,test=scores(test.condition_label,pred),counts=dict(train=len(tr),validation=len(va),test=len(test),removed_duplicates_or_conflicts=before-len(d)),label_names={str(k):v for k,v in names.items()},leakage_check='Exact normalized-document hashes disjoint; near-duplicate and author overlap not established')
 joblib.dump(pipe,ROOT/'models/text_classifier.joblib');dump('text_metrics.json',result)
 out=test[['document_hash','condition_label','medical_abstract']].copy();out['predicted_label']=pred;out['correct']=out.condition_label==out.predicted_label;out.to_csv(ROOT/'results/text_test_predictions.csv',index=False);out[~out.correct].head(50).to_csv(ROOT/'results/text_error_analysis.csv',index=False)
 fig,ax=plt.subplots(figsize=(8,6));ConfusionMatrixDisplay.from_predictions(test.condition_label,pred,ax=ax,colorbar=False);ax.set_title('Medical text test confusion matrix');fig.tight_layout();fig.savefig(ROOT/'results/text_confusion_matrix.png',dpi=160);plt.close(fig)
 # Apply the trained pipeline to the original Part II narrative documents.
 samples=[]
 for p in sorted((ROOT/'data/curated').glob('*article.txt')):
  x=p.read_text();label=int(pipe.predict([x])[0]);samples.append(dict(object_key='curated/'+p.name,predicted_label=label,predicted_topic=names[label],usage='Out-of-domain educational routing example; not patient evidence'))
 pd.DataFrame(samples).to_csv(ROOT/'results/part2_document_analysis.csv',index=False)
 return result

if __name__=='__main__':
 print(json.dumps(train_text()['test'],indent=2))
