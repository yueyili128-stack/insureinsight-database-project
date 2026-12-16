"""Authorized, transactional ORM workflows for applications and policy issuance."""
from datetime import datetime,timezone,date,timedelta
from decimal import Decimal
import hashlib
from sqlalchemy import select,text,exists
from .security import Auth,AccessDenied
from .inference import assess,calculate,SELECTION
from .rules import QUOTE_VALIDITY_DAYS,REVIEWED_MONTHLY_MAX,REVIEW_REASON_MAX_LENGTH
now=lambda:datetime.now(timezone.utc)
def record(s,db,actor,action,kind,entity_id,details=None):
 s.add(db.table('AuditEvent')(actor_id=actor,action=action,entity_type=kind,entity_id=entity_id,details=details or {},created_at=now()))
class Workflow:
 def __init__(self,db):self.db=db;self.auth=Auth(db)
 def submit(self,user_id,plan_id,coverage,values,request_key):
  inputs,score,band=assess(values);band,base,rate,amount=calculate(score,coverage)
  if not request_key or len(request_key)>100:raise ValueError('A request identifier is required')
  T=self.db.table
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'CUSTOMER'})
   lock=int(hashlib.sha256(f'{user_id}:{request_key}'.encode()).hexdigest()[:15],16);s.execute(text('SELECT pg_advisory_xact_lock(:key)'),{'key':lock})
   prior=s.scalar(select(T('AuditEvent')).where(T('AuditEvent').actor_id==user_id,T('AuditEvent').action=='SUBMIT',T('AuditEvent').details['request_key'].astext==request_key))
   if prior:return prior.entity_id
   if not s.get(T('ProductPlan'),int(plan_id)):raise ValueError('Unknown product')
   deployment=s.get(T('ModelDeployment'),'health');model=s.get(T('ModelVersion'),deployment.model_version_id)
   if model.version_tag!='p3-health-v2':raise ValueError('No compatible health model is deployed')
   rules=s.scalar(select(T('PricingRuleSet')).where(T('PricingRuleSet').plan_id==plan_id,T('PricingRuleSet').version_tag==SELECTION['quote_rule_version']))
   if not rules:raise ValueError('No compatible simulated pricing rule for this product')
   survey=T('PatientHealthSurvey')(customer_id=user.customer_id,surveyed_at=now(),sex_at_survey='UNKNOWN',smoking_status='UNKNOWN',alcohol_level='UNKNOWN',diet_quality='UNKNOWN',stress_level='UNKNOWN',bmi=inputs['BMI'],physically_active=bool(inputs['PhysActivity']),smoked_100_lifetime=bool(inputs['Smoker']),age_band_code=int(inputs['Age']),high_bp=bool(inputs['HighBP']),high_chol=bool(inputs['HighChol']),heart_disease_or_attack=bool(inputs['HeartDiseaseorAttack']),general_health_code=int(inputs['GenHlth']));s.add(survey);s.flush()
   assessment=T('HealthAssessment')(survey_id=survey.id,model_version_id=model.id,probability=score,risk_tier=band,assessed_at=now());s.add(assessment);s.flush()
   application=T('InsuranceApplication')(customer_id=user.customer_id,plan_id=plan_id,status='QUOTED',coverage_amount=Decimal(str(coverage)),submitted_at=now());s.add(application);s.flush()
   proposal=T('Quote')(application_id=application.id,assessment_id=assessment.id,rule_set_id=rules.id,version_no=1,base_premium=base,adjustment=rate,suggested_premium=amount,currency='USD',status='PROPOSED',created_at=now(),calculation_snapshot={'simulation':True,'input_features':inputs,'model_version':model.version_tag,'rule_version':rules.version_tag,'request_key':request_key});s.add(proposal);s.flush()
   record(s,self.db,user.id,'SUBMIT','Quote',proposal.id,{'request_key':request_key});return proposal.id
 def list_quotes(self,user_id,limit=50):
  T=self.db.table;Q,A,C,H,R=[T(x) for x in ['Quote','InsuranceApplication','Customer','HealthAssessment','QuoteReview']];E=T('ApplicationEvent')
  with self.db.session() as s:
   user=self.auth.require(s,user_id,{'CUSTOMER','REVIEWER','ADMIN'})
   query=select(Q.id.label('quote_id'),A.id.label('application_id'),C.display_name.label('customer'),H.probability.label('score'),H.risk_tier.label('band'),Q.suggested_premium.label('suggested_monthly'),A.coverage_amount.label('coverage'),Q.base_premium.label('base_monthly'),Q.adjustment,R.reason.label('review_reason'),Q.created_at,R.decision,R.approved_premium,exists(select(E.id).where(E.quote_id==Q.id,E.event_type=='ACCEPTED')).label('accepted'),select(E.contract_id).where(E.quote_id==Q.id,E.event_type=='ISSUED').scalar_subquery().label('contract_id')).join(A,A.id==Q.application_id).join(C,C.id==A.customer_id).join(H,H.id==Q.assessment_id).outerjoin(R,R.quote_id==Q.id)
   if user.role=='CUSTOMER':query=query.where(A.customer_id==user.customer_id)
   return [dict(x) for x in s.execute(query.order_by(Q.created_at.desc(),Q.id.desc()).limit(min(max(int(limit),1),100))).mappings()]
 def review(self,user_id,quote_id,decision,reason,amount=None):
  if decision not in ['APPROVE','MODIFY','REJECT'] or not reason.strip():raise ValueError('A valid decision and reason are required')
  T=self.db.table
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'REVIEWER','ADMIN'});q=s.scalar(select(T('Quote')).where(T('Quote').id==quote_id).with_for_update())
   if not q:raise ValueError('Unknown quote')
   if s.scalar(select(T('QuoteReview').id).where(T('QuoteReview').quote_id==q.id)):raise ValueError('Quote already reviewed; create a new quote revision')
   approved=None if decision=='REJECT' else q.suggested_premium if decision=='APPROVE' else Decimal(str(amount))
   if approved is not None and (not approved.is_finite() or approved<=0 or approved>REVIEWED_MONTHLY_MAX or approved!=approved.quantize(Decimal('.01'))):raise ValueError('Reviewed amount must be positive, finite and have at most two decimal places')
   review=T('QuoteReview')(quote_id=q.id,reviewer=user.username,decision=decision,approved_premium=approved,reason=reason.strip()[:REVIEW_REASON_MAX_LENGTH],reviewed_at=now());s.add(review);s.flush();record(s,self.db,user.id,'REVIEW','Quote',q.id,{'decision':decision});return review.id
 def accept(self,user_id,quote_id):
  T=self.db.table
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'CUSTOMER'});q=s.scalar(select(T('Quote')).where(T('Quote').id==quote_id).with_for_update())
   if not q:raise ValueError('Unknown quote')
   application=s.get(T('InsuranceApplication'),q.application_id)
   if application.customer_id!=user.customer_id:raise AccessDenied('This quote belongs to another customer')
   existing=s.scalar(select(T('ApplicationEvent').id).where(T('ApplicationEvent').quote_id==q.id,T('ApplicationEvent').event_type=='ACCEPTED'))
   if existing:return existing
   review=s.scalar(select(T('QuoteReview')).where(T('QuoteReview').quote_id==q.id))
   if not review or review.decision=='REJECT':raise ValueError('Only an approved or modified quote can be accepted')
   if q.created_at+timedelta(days=QUOTE_VALIDITY_DAYS)<now():raise ValueError('Quote expired')
   event=T('ApplicationEvent')(quote_id=q.id,event_type='ACCEPTED',actor_id=user.id,created_at=now());s.add(event);application.status='ACCEPTED';s.flush();record(s,self.db,user.id,'ACCEPT','Quote',q.id);return event.id
 def _premium(self,s,benefit_id,amount):
  T=self.db.table;template=s.scalar(select(T('ContractPremium')).order_by(T('ContractPremium').id).limit(1))
  if not template:raise ValueError('Demonstration selling context is unavailable')
  premium=T('ContractPremium')(benefit_id=benefit_id,selling_manager_contract_id=template.selling_manager_contract_id,premium_code='P4-MONTHLY',sale_state=template.sale_state,annualized_premium=amount*12,application_date=date.today(),effective_start=date.today());s.add(premium);s.flush();return premium.id
 def issue(self,user_id,quote_id):
  T=self.db.table
  with self.db.session.begin() as s:
   user=self.auth.require(s,user_id,{'REVIEWER','ADMIN'});q=s.scalar(select(T('Quote')).where(T('Quote').id==quote_id).with_for_update())
   if not q:raise ValueError('Unknown quote')
   previous=s.scalar(select(T('ApplicationEvent')).where(T('ApplicationEvent').quote_id==q.id,T('ApplicationEvent').event_type=='ISSUED'))
   if previous:return previous.contract_id
   if not s.scalar(select(T('ApplicationEvent').id).where(T('ApplicationEvent').quote_id==q.id,T('ApplicationEvent').event_type=='ACCEPTED')):raise ValueError('Customer must accept the reviewed quote first')
   review=s.scalar(select(T('QuoteReview')).where(T('QuoteReview').quote_id==q.id));application=s.get(T('InsuranceApplication'),q.application_id)
   if not review or review.decision=='REJECT' or not review.approved_premium:raise ValueError('A valid reviewed amount is required')
   if q.created_at+timedelta(days=QUOTE_VALIDITY_DAYS)<now():raise ValueError('Quote expired')
   company=s.scalar(select(T('Company')).limit(1));contract=T('Contract')(company_code=company.company_code,account_id=None,plan_id=application.plan_id,contract_number=f'P4-{application.id}-{q.id}',status='ACTIVE',effective_start=date.today());s.add(contract);s.flush()
   benefit=T('ContractBenefit')(contract_id=contract.id,benefit_code='P4-BASE',benefit_type='LIFE',coverage_amount=application.coverage_amount,effective_start=date.today());s.add(benefit);s.flush()
   for role in ['OWNER','PAYER','INSURED']:s.add(T('ContractParty')(contract_id=contract.id,customer_id=application.customer_id,party_role=role,effective_start=date.today()))
   self._premium(s,benefit.id,review.approved_premium)
   s.add(T('ApplicationEvent')(quote_id=q.id,event_type='ISSUED',actor_id=user.id,contract_id=contract.id,created_at=now()));application.status='ISSUED';record(s,self.db,user.id,'ISSUE','Contract',contract.id,{'quote_id':q.id,'monthly_premium':str(review.approved_premium)});return contract.id
 def policies(self,user_id):
  T=self.db.table;E,Q,A,C,P,B=[T(x) for x in ['ApplicationEvent','Quote','InsuranceApplication','Contract','ContractPremium','ContractBenefit']]
  with self.db.session() as s:
   user=self.auth.require(s,user_id,{'CUSTOMER','REVIEWER','ADMIN'});query=select(C.id,C.contract_number,C.status,B.coverage_amount,(P.annualized_premium/12).label('monthly_premium'),E.quote_id).join(E,E.contract_id==C.id).join(Q,Q.id==E.quote_id).join(A,A.id==Q.application_id).join(B,B.contract_id==C.id).join(P,P.benefit_id==B.id)
   if user.role=='CUSTOMER':query=query.where(A.customer_id==user.customer_id)
   return [dict(x) for x in s.execute(query.order_by(C.id.desc()).limit(100)).mappings()]
