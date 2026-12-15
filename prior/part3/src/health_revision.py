"""Health v2: common grouped splits, nested sample sizes, calibration and uncertainty.
Selection and calibration never fit on the final test partition. This is a
same-source iterative development study, not external or clinical validation.
"""
from pathlib import Path
import json,hashlib,time
import numpy as np,pandas as pd,joblib
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV,calibration_curve
from sklearn.frozen import FrozenEstimator
from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss,log_loss,accuracy_score,f1_score,confusion_matrix,classification_report,ConfusionMatrixDisplay,precision_recall_curve,roc_curve
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/health_revision';SEED=2433
FOUR=['BMI','PhysActivity','Smoker','Age'];EIGHT=FOUR+['HighBP','HighChol','HeartDiseaseorAttack','GenHlth']
def save(name,value):(OUT/name).write_text(json.dumps(value,indent=2))
def metrics(y,p,t=.5,weights=None):
 pred=p>=t;tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1],sample_weight=weights).ravel()
 return dict(roc_auc=float(roc_auc_score(y,p,sample_weight=weights)),average_precision=float(average_precision_score(y,p,sample_weight=weights)),brier_score=float(brier_score_loss(y,p,sample_weight=weights)),log_loss=float(log_loss(y,p,sample_weight=weights,labels=[0,1])),accuracy=float(accuracy_score(y,pred,sample_weight=weights)),macro_f1=float(f1_score(y,pred,average='macro',sample_weight=weights)),recall=float(tp/max(tp+fn,1)),precision=float(tp/max(tp+fp,1)),false_positive_rate=float(fp/max(fp+tn,1)),flagged_fraction=float(np.average(pred,weights=weights)))
def prepare():
 d=pd.read_csv(ROOT/'data/raw/cdc_indicators.csv');d['source_row']=np.arange(len(d));d['profile_key']=d[FOUR].astype(str).agg('|'.join,axis=1);d['profile_hash']=d.profile_key.map(lambda x:hashlib.sha256(x.encode()).hexdigest())
 assert len(d)==253680 and not d[EIGHT+['Diabetes_binary']].isna().any().any()
 # Fixed grouping of the baseline's four inputs is shared by all candidates.
 restidx,testidx=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=SEED+20).split(d,groups=d.profile_hash));rest=d.iloc[restidx];test=d.iloc[testidx]
 trainidx,otheridx=next(GroupShuffleSplit(n_splits=1,test_size=.375,random_state=SEED+21).split(rest,groups=rest.profile_hash));train=rest.iloc[trainidx];other=rest.iloc[otheridx]
 calidx,validx=next(GroupShuffleSplit(n_splits=1,test_size=.5,random_state=SEED+22).split(other,groups=other.profile_hash));cal=other.iloc[calidx];val=other.iloc[validx]
 parts={'train':train,'calibration':cal,'validation':val,'test':test};allrows=pd.concat([x.assign(split=name) for name,x in parts.items()])
 allrows[['source_row','profile_hash','split']].to_csv(ROOT/'data/health_split_manifest.csv',index=False)
 allrows[['source_row']+EIGHT+['Diabetes_binary','split']].to_csv(ROOT/'data/curated/health_model_input.csv',index=False)
 assert (allrows.groupby('profile_hash').split.nunique()==1).all()
 original=set(pd.read_csv(ROOT/'data/curated/cdc_indicators_sample.csv').source_row)
 manifest=dict(seed=SEED,group_definition=FOUR,features=EIGHT,partitions={n:dict(rows=len(x),groups=x.profile_hash.nunique(),positive_fraction=float(x.Diabetes_binary.mean())) for n,x in parts.items()},source_rows=len(d),historical_sample_rows_in_new_test=int(test.source_row.isin(original).sum()),scope='Source and earlier sample were previously explored. Fresh frozen partition for this revision; not a pristine external holdout. Only revision training/calibration partitions fit models.',split_policy='GroupShuffleSplit by identical four-input profile; sample proportions are group-based and row counts can differ from nominal proportions')
 save('split_design.json',manifest);return parts,manifest

def main():
 OUT.mkdir(parents=True,exist_ok=True);parts,design=prepare();tr,cal,va,te=[parts[x] for x in ['train','calibration','validation','test']];y='Diabetes_binary';order=np.random.default_rng(SEED).permutation(len(tr));models={};comparisons=[]
 for size in [5000,20000,len(tr)]:
  subset=tr.iloc[order[:size]]
  for name,features in [('four_logistic',FOUR),('eight_logistic',EIGHT)]:
   pipe=Pipeline([('scale',StandardScaler()),('classifier',LogisticRegression(max_iter=500,random_state=SEED))]);start=time.perf_counter();pipe.fit(subset[features],subset[y]);v=metrics(va[y],pipe.predict_proba(va[features])[:,1]);comparisons.append(dict(candidate=name,training_rows=len(subset),training_seconds=time.perf_counter()-start,**v))
   if size==len(tr):models[name]=(pipe,features)
   print('TRAINED',name,len(subset),flush=True)
 rf=RandomForestClassifier(n_estimators=160,max_depth=10,min_samples_leaf=40,n_jobs=2,random_state=SEED);start=time.perf_counter();rf.fit(tr[EIGHT],tr[y]);models['eight_random_forest']=(rf,EIGHT);comparisons.append(dict(candidate='eight_random_forest',training_rows=len(tr),training_seconds=time.perf_counter()-start,**metrics(va[y],rf.predict_proba(va[EIGHT])[:,1])))
 pd.DataFrame(comparisons).to_csv(OUT/'validation_comparison.csv',index=False)
 # Promote an eight-feature candidate by validation AUC; the four-feature fit is a comparator.
 full=[row for row in comparisons if row['training_rows']==len(tr)];eligible=[x for x in full if x['candidate'].startswith('eight_')];winner=max(eligible,key=lambda row:row['roc_auc'])['candidate'];base,features=models[winner]
 calibrated=CalibratedClassifierCV(FrozenEstimator(base),method='sigmoid');calibrated.fit(cal[features],cal[y]);options={'uncalibrated':base,'sigmoid':calibrated};calmetrics={n:metrics(va[y],m.predict_proba(va[features])[:,1]) for n,m in options.items()};method=min(calmetrics,key=lambda n:calmetrics[n]['brier_score']);selected=options[method];vp=selected.predict_proba(va[features])[:,1]
 thresholds=np.round(np.arange(.05,.951,.01),2);table=pd.DataFrame([dict(threshold=float(t),**metrics(va[y],vp,t)) for t in thresholds]);threshold=float(table.sort_values(['macro_f1','threshold'],ascending=[False,True]).iloc[0].threshold);table.to_csv(OUT/'validation_thresholds.csv',index=False)
 comparator_validation=models['four_logistic'][0].predict_proba(va[FOUR])[:,1]
 comparator_threshold=float(max(thresholds,key=lambda value:f1_score(va[y],comparator_validation>=value,average='macro')))
 # Quote quantiles are chosen from validation scores, not final test outcomes.
 boundaries=np.round(np.quantile(vp,[.6,.85]),6);assert 0<boundaries[0]<boundaries[1]<1
 frozen=dict(model_version='p3-health-v2',selected=winner,features=features,calibration=method,calibration_selection='Minimum validation Brier score; calibrator fit only on calibration partition',decision_threshold=threshold,comparator_threshold=comparator_threshold,quote_rule_version='SIM-2026-H2',quote_boundaries=boundaries.tolist(),quote_policy='Validation score 60th and 85th percentiles; fictional workload scenario, not actuarial thresholds',candidate_selection='Eight-feature candidate with highest validation ROC-AUC; four-input model retained as common-split comparator',test_access='All selection choices frozen before revision test evaluation')
 save('frozen_selection.json',frozen);joblib.dump(selected,ROOT/'models/health_classifier.joblib');joblib.dump(models['four_logistic'][0],ROOT/'models/health_four_comparator.joblib');joblib.dump(base,ROOT/'models/health_eight_uncalibrated.joblib')
 p=selected.predict_proba(te[features])[:,1];p4=models['four_logistic'][0].predict_proba(te[FOUR])[:,1];uncal=base.predict_proba(te[features])[:,1]
 result=dict(task='Concurrent prediabetes OR diabetes classification',version='p3-health-v2',selected=winner,features=features,calibration=method,decision_threshold=threshold,candidates={x['candidate']:dict(validation=x) for x in full},calibration_validation=calmetrics,test=metrics(te[y],p,threshold),counts={n:len(x) for n,x in parts.items()},positive_prevalence=float(te[y].mean()),limitations=['Same-source iterative experiment, not external validation','Cross-sectional status, not future disease onset or claims cost','Group-disjoint baseline four-input profiles; no established patient identity','Calibration is statistical on held-out research records, not clinical validation'],subgroups={})
 result['test']['classification_report']=classification_report(te[y],p>=threshold,output_dict=True,zero_division=0)
 for sex,sub in te.groupby('Sex'):
  ix=te.index.get_indexer(sub.index);result['subgroups'][str(sex)]=dict(n=len(sub),**metrics(sub[y],p[ix],threshold))
 (ROOT/'results/health_metrics.json').write_text(json.dumps(result,indent=2));combined=json.loads((ROOT/'results/model_metrics.json').read_text()) if (ROOT/'results/model_metrics.json').exists() else {};combined['health']=result;(ROOT/'results/model_metrics.json').write_text(json.dumps(combined,indent=2))
 output=te[['source_row']+features+[y]].copy();output['profile_hash']=te.profile_hash;output['model_score']=p;output['four_feature_score']=p4;output['uncalibrated_eight_score']=uncal;output['predicted_class']=(p>=threshold).astype(int);output.to_csv(ROOT/'results/health_test_predictions.csv',index=False)
 # Paired cluster bootstrap: resample four-input profile groups, not correlated rows.
 groups,codes=np.unique(te.profile_hash,return_inverse=True);rng=np.random.default_rng(SEED+50);boot=[]
 for _ in range(200):
  weights=np.bincount(rng.integers(0,len(groups),len(groups)),minlength=len(groups))[codes]
  if np.unique(te[y].to_numpy()[weights>0]).size<2:continue
  m=metrics(te[y],p,threshold,weights);m4=metrics(te[y],p4,comparator_threshold,weights);boot.append(dict(**m,auc_difference=m['roc_auc']-m4['roc_auc'],ap_difference=m['average_precision']-m4['average_precision'],brier_difference=m['brier_score']-m4['brier_score']))
 intervals={n:dict(lower=float(np.quantile([b[n] for b in boot],.025)),upper=float(np.quantile([b[n] for b in boot],.975))) for n in boot[0]};save('confidence_intervals.json',dict(method='200 paired profile-cluster bootstrap replicates; percentile 95% intervals; fitted-model conditional uncertainty, not training uncertainty',replicates=len(boot),groups=len(groups),intervals=intervals))
 save('test_comparison.json',dict(four_feature_logistic=metrics(te[y],p4,comparator_threshold),selected_eight_feature=metrics(te[y],p,threshold),uncalibrated_eight=metrics(te[y],uncal,threshold),note='Each model uses its own validation-selected Macro-F1 threshold on the same grid; AUC/AP/Brier are threshold-free. Historical v1 metrics use a different partition and are not a common-test comparison.'))
 # Calibration table and plots are descriptive test evaluation only.
 calibrationrows=[]
 for name,prob in [('four_logistic',p4),('eight_uncalibrated',uncal),('eight_selected',p)]:
  for binid in range(10):
   mask=(prob>=binid/10)&((prob<(binid+1)/10) if binid<9 else (prob<=1))
   if mask.any():calibrationrows.append(dict(model=name,bin=binid,count=int(mask.sum()),mean_score=float(prob[mask].mean()),positive_fraction=float(te[y].to_numpy()[mask].mean())))
 pd.DataFrame(calibrationrows).to_csv(OUT/'test_calibration_bins.csv',index=False)
 fig,axes=plt.subplots(1,2,figsize=(10,4))
 for name,prob in [('Four-input LR',p4),('Selected eight-input',p)]:
  fpr,tpr,_=roc_curve(te[y],prob);axes[0].plot(fpr,tpr,label=name);prec,rec,_=precision_recall_curve(te[y],prob);axes[1].plot(rec,prec,label=name)
 axes[0].set(xlabel='False positive rate',ylabel='True positive rate',title='Common test ROC');axes[1].set(xlabel='Recall',ylabel='Precision',title='Common test precision recall')
 for ax in axes:ax.legend()
 fig.tight_layout();fig.savefig(OUT/'discrimination.png',dpi=160);plt.close(fig)
 fig,ax=plt.subplots(figsize=(6,4))
 for name,prob in [('Four-input LR',p4),('Eight uncalibrated',uncal),('Eight selected',p)]:
  a,b=calibration_curve(te[y],prob,n_bins=10,strategy='quantile');ax.plot(b,a,marker='o',label=name)
 ax.plot([0,1],[0,1],'k--');ax.set(xlabel='Mean model score',ylabel='Observed positive fraction',title='Test calibration');ax.legend();fig.tight_layout();fig.savefig(OUT/'calibration.png',dpi=160);plt.close(fig)
 fig,ax=plt.subplots(figsize=(6,4));ax.plot(table.threshold,table.recall,label='Recall');ax.plot(table.threshold,table.false_positive_rate,label='False positive rate');ax.plot(table.threshold,table.flagged_fraction,label='Flagged fraction');ax.axvline(threshold,color='black',linestyle='--');ax.set(xlabel='Threshold',ylabel='Fraction',title='Validation threshold tradeoff');ax.legend();fig.tight_layout();fig.savefig(OUT/'threshold_tradeoff.png',dpi=160);plt.close(fig)
 fig,ax=plt.subplots(figsize=(6,4))
 for name in ['four_logistic','eight_logistic']:
  rows=[x for x in comparisons if x['candidate']==name];ax.plot([x['training_rows'] for x in rows],[x['roc_auc'] for x in rows],marker='o',label=name)
 ax.set(xlabel='Training rows',ylabel='Validation ROC AUC',title='Nested training sample comparison');ax.legend();fig.tight_layout();fig.savefig(OUT/'learning_curve.png',dpi=160);plt.close(fig)
 fig,ax=plt.subplots(figsize=(5,4));ConfusionMatrixDisplay.from_predictions(te[y],p>=threshold,ax=ax,colorbar=False);fig.tight_layout();fig.savefig(ROOT/'results/health_confusion_matrix.png',dpi=160);plt.close(fig)
 # Report old/new band occupancy on validation; no test-based rule tuning.
 from collections import Counter
 save('pricing_compatibility.json',dict(version='SIM-2026-H2',model_version='p3-health-v2',old_boundaries=[.35,.65],new_boundaries=boundaries.tolist(),validation_counts_old=dict(Counter(np.where(vp<.35,'LOW',np.where(vp<.65,'MEDIUM','HIGH')))),validation_counts_new=dict(Counter(np.where(vp<boundaries[0],'LOW',np.where(vp<boundaries[1],'MEDIUM','HIGH')))),adjustments=[0,.1,.2],interpretation='New simulation version tied to score distribution; not a rate adequacy study'))
 baselines=json.loads((ROOT/'results/baselines.json').read_text()) if (ROOT/'results/baselines.json').exists() else {};major=int(tr[y].mode()[0]);baselines['health']=dict(majority_class=major,accuracy=float((te[y]==major).mean()),macro_f1=float(f1_score(te[y],np.full(len(te),major),average='macro')));(ROOT/'results/baselines.json').write_text(json.dumps(baselines,indent=2))
 quality=json.loads((ROOT/'data/quality_report.json').read_text()) if (ROOT/'data/quality_report.json').exists() else {};quality['health_split_rows']=result['counts'];quality['health_v2_source_rows']=len(pd.concat(parts.values()));(ROOT/'data/quality_report.json').write_text(json.dumps(quality,indent=2))
 print(json.dumps(dict(selected=winner,calibration=method,threshold=threshold,counts=result['counts'],test_auc=result['test']['roc_auc'],four_test_auc=roc_auc_score(te[y],p4),quote_boundaries=boundaries.tolist())),flush=True)
if __name__=='__main__':main()
