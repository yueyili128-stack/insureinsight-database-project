"""Transparent fictional pricing. Never suitable for real insurance decisions."""
from decimal import Decimal,ROUND_HALF_UP
import json
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
SELECTION=json.loads((ROOT/'results/health_revision/frozen_selection.json').read_text()) if (ROOT/'results/health_revision/frozen_selection.json').exists() else json.loads((ROOT/'results/Evaluation.json').read_text())['results/health_revision/frozen_selection.json']
RULE_VERSION=SELECTION['quote_rule_version'];BOUNDARIES=SELECTION['quote_boundaries'];RATES={'LOW':Decimal('0.00'),'MEDIUM':Decimal('0.10'),'HIGH':Decimal('0.20')}
def tier(score):
 if not 0<=score<=1:raise ValueError('Score outside [0,1]')
 normalized=float(Decimal(str(score)).quantize(Decimal('0.000001'),ROUND_HALF_UP))
 return 'LOW' if normalized<BOUNDARIES[0] else 'MEDIUM' if normalized<BOUNDARIES[1] else 'HIGH'
def quote(score,coverage=100000,base=100):
 if coverage<=0 or base<=0:raise ValueError('Positive coverage and base premium required')
 band=tier(score);b=(Decimal(str(base))*Decimal(str(coverage))/Decimal('100000')).quantize(Decimal('.01'),ROUND_HALF_UP);rate=RATES[band];amount=(b*(1+rate)).quantize(Decimal('.01'),ROUND_HALF_UP)
 return dict(rule_version=RULE_VERSION,model_score=float(score),risk_tier=band,coverage_amount=coverage,base_premium=str(b),adjustment=str(rate),suggested_premium=str(amount),currency='USD',review_status='PENDING_REVIEW',is_simulation=True,reason=f'Fictional scenario: {band} band; {rate*100}% adjustment; not actuarial pricing')
def main():
 d=pd.read_csv(ROOT/'results/health_test_predictions.csv');d['band']=d.model_score.map(tier)
 selected=[d[d.band==band].head(1) for band in ['LOW','MEDIUM','HIGH']]
 picked=pd.concat(selected);d=pd.concat([picked,d[~d.source_row.isin(picked.source_row)].head(17)])
 rows=[dict(synthetic_application_id=i+1,research_source_row=int(r.source_row),**quote(r.model_score)) for i,r in enumerate(d.itertuples())]
 pd.DataFrame(rows).to_csv(ROOT/'results/sample_quotes.csv',index=False)
 (ROOT/'results/pricing_rules.json').write_text(json.dumps(dict(version=RULE_VERSION,base_monthly_usd=100,reference_coverage=100000,score_band_boundaries=BOUNDARIES,model_version=SELECTION['model_version'],selection_basis='Validation score quantiles 0.60 and 0.85; six-decimal score comparison',adjustments={k:str(v) for k,v in RATES.items()},interpretation='Fictional score bands; no calibrated disease, claim or actuarial meaning',text_affects_price=False,protected_attributes_directly_used=False),indent=2))
 # Regenerate sensitivity and readable examples with current model scores and boundaries.
 all_scores=pd.read_csv(ROOT/'results/health_test_predictions.csv');bands=all_scores.model_score.map(tier);sensitivity=[]
 for schedule,rates in [('Conservative',[0,.05,.1]),('Demonstration',[0,.1,.2]),('HigherAdjustment',[0,.15,.3])]:
  sensitivity.append(dict(schedule=schedule,public_research_profiles=len(all_scores),low_adjustment=rates[0],medium_adjustment=rates[1],high_adjustment=rates[2],mean_hypothetical_monthly_usd=round((100*(1+bands.map(dict(zip(['LOW','MEDIUM','HIGH'],rates))))).mean(),2),low_profiles=int((bands=='LOW').sum()),medium_profiles=int((bands=='MEDIUM').sum()),high_profiles=int((bands=='HIGH').sum()),interpretation='Fictional health-v2 sensitivity; not claim cost, actuarial adequacy or actual revenue'))
 pd.DataFrame(sensitivity).to_csv(ROOT/'results/pricing_sensitivity.csv',index=False)
 text='# Example results\n\nPublic feature profiles are assigned to fictional customers only to demonstrate versioned health-v2 inference and simulated quotes.\n\n'
 for row in rows[:3]:text+=f"Application {row['synthetic_application_id']}: score {row['model_score']:.6f}, band {row['risk_tier']}, simulated monthly USD {row['suggested_premium']}, rule {row['rule_version']}.\n\n"
 text+='All proposals start pending review. One synthetic approval fixture tests review storage; it is not a real underwriting decision. Original and reviewed amounts remain separate. The older snapshot is retained under baseline/health_v1/. Text topics never affect price.\n'
 (ROOT/'results/Example_Results.md').write_text(text)

if __name__=='__main__':main()
