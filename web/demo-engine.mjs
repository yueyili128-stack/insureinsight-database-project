import rules from './assets/business_rules.json' with {type:'json'};
export {rules};
// Browser-only execution of the frozen forest and an explicitly simulated workflow.
export function probability(model, inputs){
 const x=model.features.map(k=>{const v=inputs[k];if(typeof v!=='number'||!Number.isFinite(v))throw Error('All eight health inputs must be known finite numbers.');if(k==='BMI'?v<12||v>70:k==='Age'?!Number.isInteger(v)||v<1||v>13:k==='GenHlth'?!Number.isInteger(v)||v<1||v>5:![0,1].includes(v))throw Error('Invalid '+k);return Math.fround(v)});
 let total=0;for(const t of model.trees){let n=0;while(t.left[n]!==-1)n=x[t.feature[n]]<=t.threshold[n]?t.left[n]:t.right[n];total+=t.probability[n]}return total/model.trees.length;
}
export function price(model,inputs,coverage){
 if(!Number.isFinite(coverage)||coverage<rules.coverage_min||coverage>rules.coverage_max||Math.abs(coverage*100-Math.round(coverage*100))>1e-7)throw Error('Coverage must be USD 1,000–1,000,000 with at most two decimal places.');
 const score=Math.round(probability(model,inputs)*1e6)/1e6,band=score<model.boundaries[0]?'LOW':score<model.boundaries[1]?'MEDIUM':'HIGH',percent={LOW:0,MEDIUM:10,HIGH:20}[band];
 const coverageCents=Math.round(coverage*100),baseCents=Math.floor((coverageCents+500)/1000),premiumCents=Math.floor((baseCents*(100+percent)+50)/100);
 return {score,band,base_monthly:baseCents/100,adjustment:percent/100,suggested_monthly:premiumCents/100};
}
function checkExpiry(q,now){const created=Date.parse(q.created_at);if(!Number.isFinite(created))throw Error('Invalid quote creation time.');if(created+rules.quote_validity_days*86400000<now)throw Error('Quote expired.');}
export function transition(q,action,role,value={},now=Date.now()){
 if(action==='review'){
  if(!['REVIEWER','ADMIN'].includes(role))throw Error('Switch to Reviewer to review.');
  if(q.decision)throw Error('This proposal already has a decision.');
  if(!['APPROVE','MODIFY','REJECT'].includes(value.decision)||!value.reason?.trim())throw Error('Select a decision and enter a review reason.');
  const amount=value.decision==='REJECT'?null:value.decision==='MODIFY'?Number(value.amount):q.suggested_monthly;
  if(amount!==null&&(!Number.isFinite(amount)||amount<=0||amount>rules.reviewed_monthly_max||Math.abs(amount*100-Math.round(amount*100))>1e-7))throw Error('Reviewed price must be positive, at most USD 100,000 and have at most two decimals.');
  Object.assign(q,{decision:value.decision,approved_monthly:amount,review_reason:value.reason.trim().slice(0,rules.review_reason_max_length)});
 }else if(action==='accept'){
  if(role!=='CUSTOMER')throw Error('Switch to Customer to accept.');if(q.accepted)return q;
  if(!['APPROVE','MODIFY'].includes(q.decision))throw Error('Human approval is required first.');checkExpiry(q,now);q.accepted=true;
 }else if(action==='issue'){
  if(!['REVIEWER','ADMIN'].includes(role))throw Error('Switch to Reviewer to issue.');if(q.contract_id)return q;
  if(!q.accepted)throw Error('Customer acceptance is required first.');
  if(!['APPROVE','MODIFY'].includes(q.decision)||!Number.isFinite(q.approved_monthly)||q.approved_monthly<=0)throw Error('A valid reviewed amount is required.');
  checkExpiry(q,now);q.contract_id=q.quote_id;
 }else throw Error('Unsupported workflow action.');return q;
}
