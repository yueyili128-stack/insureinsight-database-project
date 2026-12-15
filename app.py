"""English Streamlit interface; all writes call authorized transactional services."""
import uuid,time
from decimal import Decimal
import pandas as pd
import streamlit as st
from sqlalchemy import select
from insureinsight.db import Database
from insureinsight.security import Auth,AccessDenied
from insureinsight.service import Workflow
from insureinsight.pipeline import Documents,LABELS
from insureinsight.config import DATABASE_URL
st.set_page_config(page_title='InsureInsight',page_icon='◈',layout='wide')
st.markdown('''<style>.stApp{background:#f5f7fa}h1,h2,h3{color:#14243c}section[data-testid="stSidebar"]{background:#e6edf5}.block-container{padding-top:2rem;max-width:1250px}div[data-testid="stMetric"]{background:white;border:1px solid #dce3eb;padding:18px;border-radius:12px}</style>''',unsafe_allow_html=True)
@st.cache_resource
def connect():return Database(DATABASE_URL)
try:db=connect()
except Exception:st.error('Database is unavailable. Start the application using python scripts/run_local.py.');st.stop()
auth=Auth(db);flow=Workflow(db);documents=Documents(db)
if 'user_id' not in st.session_state:
 st.title('InsureInsight');st.subheader('Health insights. Reviewed decisions. Traceable policies.')
 st.caption('Academic insurance workflow. Use fictional or public examples only. Prices are simulations.')
 with st.form('login',clear_on_submit=True):
  username=st.text_input('Username');password=st.text_input('Password',type='password');login=st.form_submit_button('Sign in',type='primary')
 if login:
  if time.time()<st.session_state.get('locked_until',0):st.error('Please wait before trying again.')
  else:
   try:st.session_state.user_id=auth.login(username,password);st.session_state.login_attempts=0;st.rerun()
   except AccessDenied:
    st.session_state.login_attempts=st.session_state.get('login_attempts',0)+1
    if st.session_state.login_attempts>=5:st.session_state.locked_until=time.time()+60
    st.error('Invalid username or password')
 st.info('Accounts are created locally during setup. Use the private password chosen by the person running this demonstration.')
 st.stop()
uid=st.session_state.user_id
try:
 with db.session() as s:user=auth.require(s,uid,{'CUSTOMER','REVIEWER','ADMIN'});role=user.role;username=user.username
except AccessDenied:st.session_state.clear();st.rerun()
st.sidebar.title('InsureInsight');st.sidebar.caption('PART IV · END-TO-END WORKFLOW');st.sidebar.write(f'Signed in as **{username}**');st.sidebar.caption(role)
menus=(['Applications'] if role=='CUSTOMER' else [])+['Quotes','Policies','Documents']+(['Models and Pipeline'] if role!='CUSTOMER' else [])+(['Audit'] if role=='ADMIN' else [])
page=st.sidebar.radio('Workspace',menus)
if st.sidebar.button('Sign out'):st.session_state.clear();st.rerun()
st.sidebar.info('Simulated prices. Human review required. Text topics do not establish a diagnosis.')
st.title(page)
def feedback(fn):
 try:
  result=fn();st.success('Saved successfully.');return result
 except (ValueError,TypeError,ArithmeticError) as exc:st.error(str(exc));return None
 except Exception:
  import logging;logging.exception('Application operation failed');st.error('The operation could not be completed. No partial business transaction was committed.');return None
if page=='Applications':
 st.write('Create a demonstration application using eight source-compatible health inputs.')
 with db.session() as s:plans=[(p.id,p.plan_name) for p in s.scalars(select(db.table('ProductPlan')).order_by(db.table('ProductPlan').id))]
 if 'request_key' not in st.session_state:st.session_state.request_key=str(uuid.uuid4())
 with st.form('application'):
  left,right=st.columns(2)
  with left:
   plan=st.selectbox('Insurance product',[p[0] for p in plans],format_func=lambda x:dict(plans)[x]);coverage=st.number_input('Coverage amount USD',min_value=1000,value=100000,max_value=1000000,step=1000);bmi=st.number_input('BMI',min_value=12.0,max_value=70.0,value=26.0,step=.1);age=st.selectbox('Age band code',list(range(1,14)),index=7,help='Source-coded five-year bands; code 13 is the oldest group. This is not exact age.');general=st.selectbox('General health code',list(range(1,6)),index=2,help='1 excellent, 2 very good, 3 good, 4 fair, 5 poor')
  with right:
   options=['Unknown','No','Yes'];activity=st.selectbox('Physical activity',options,index=2);smoking=st.selectbox('At least 100 lifetime cigarettes',options,index=1);bp=st.selectbox('High blood pressure history',options);chol=st.selectbox('High cholesterol history',options);heart=st.selectbox('Heart disease or attack history',options)
   st.caption('Unknown values prevent inference. These are self-reported source indicators, not verified clinical findings.')
  consent=st.checkbox('I am using fictional or public demonstration data.');submitted=st.form_submit_button('Assess and create quote',type='primary')
 if submitted:
  if not consent:st.error('Confirm that this is demonstration data.')
  else:
   binary=lambda value:None if value=='Unknown' else int(value=='Yes');values=dict(BMI=bmi,Age=age,GenHlth=general,PhysActivity=binary(activity),Smoker=binary(smoking),HighBP=binary(bp),HighChol=binary(chol),HeartDiseaseorAttack=binary(heart));qid=feedback(lambda:flow.submit(uid,plan,coverage,values,st.session_state.request_key))
   if qid:st.session_state.request_key=str(uuid.uuid4());st.success(f'Quote #{qid} created and pending review. Open Quotes to inspect it.')
elif page=='Quotes':
 rows=flow.list_quotes(uid)
 st.caption('Original proposals remain immutable. Reviews, acceptance and issuance are separate records.')
 if rows:
  latest=rows[0];a,b,c=st.columns(3);a.metric('Latest score',f"{float(latest['score']):.4f}");b.metric('Suggested monthly',f"${float(latest['suggested_monthly']):,.2f}");c.metric('Review',latest['decision'] or 'PENDING')
  st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
  selected=st.selectbox('Quote to act on',[r['quote_id'] for r in rows]);record=next(r for r in rows if r['quote_id']==selected)
  if role=='CUSTOMER':
   st.write('Review the proposed or modified amount before acceptance.');st.write('Reviewed monthly amount:',str(record['approved_premium']) if record['approved_premium'] else 'Not reviewed')
   if st.button('Accept reviewed quote',type='primary'):
    if feedback(lambda:flow.accept(uid,selected)):st.rerun()
  else:
   with st.form('review'):
    decision=st.selectbox('Decision',['APPROVE','MODIFY','REJECT']);amount=st.number_input('Modified monthly amount USD',min_value=.01,value=float(record['suggested_monthly']),step=.01);reason=st.text_input('Review reason');save=st.form_submit_button('Save review',type='primary')
   if save:
    if feedback(lambda:flow.review(uid,selected,decision,reason,amount)):st.rerun()
   if st.button('Issue accepted policy'):
    cid=feedback(lambda:flow.issue(uid,selected))
    if cid:st.success(f'Policy #{cid} issued atomically. Open Policies to inspect it.')
 else:st.info('No quotations yet.')
elif page=='Policies':
 st.caption('Contracts, base benefits, parties and premium records are committed together. Monthly amounts come from the reviewed quote.')
 rows=flow.policies(uid)
 if rows:st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
 else:st.info('No policies have been issued for this account.')
elif page=='Documents':
 st.write('Source-linked educational documents. Machine topics are provisional and never change a premium.')
 if role!='CUSTOMER':
  with st.expander('Import or update a document',expanded=True):
   with st.form('document'):
    key=st.text_input('Document key',help='Reuse this key for a changed version.');title=st.text_input('Document title');source=st.text_input('Provenance or source note');upload=st.file_uploader('UTF-8 text file',type=['txt']);body=st.text_area('Or paste document text',height=130);send=st.form_submit_button('Queue document analysis',type='primary')
   if send:
    try:content=upload.getvalue().decode('utf-8') if upload else body
    except UnicodeError:st.error('The file must use UTF-8 encoding.');content=''
    result=feedback(lambda:documents.ingest(uid,key,title,content,source))
    if result:st.success(f'Document #{result[0]} '+('queued for analysis.' if result[1] else 'already exists; no duplicate was created.'))
 rows=documents.list(uid)
 if rows:st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
 if role!='CUSTOMER' and rows:
  with st.form('topic-review'):
   did=st.selectbox('Document to review',[r['id'] for r in rows]);decision=st.selectbox('Topic review',['APPROVED','REJECTED']);topics=st.multiselect('Confirmed business topics',['diabetes_prevention','physical_activity','weight_management','smoking_cessation','insurance_information']);label=st.selectbox('Verified training label',[None,1,2,3,4,5],format_func=lambda x:'Not labeled / do not train' if x is None else f'{x}: {LABELS[x]}');st.caption('Only set a label after inspecting the text. Model predictions are not ground truth.');review=st.form_submit_button('Save topic review')
  if review:
   try:
    job=documents.review(uid,did,decision,topics,label);st.success('Review saved.'+(f' Training job #{job} automatically queued.' if job else ''))
   except ValueError as exc:st.error(str(exc))
 st.subheader('Search approved current documents');query=st.text_input('Search query')
 if query:
  for item in documents.search(uid,query):
   st.markdown('**'+item['title']+'**');st.write(item['excerpt']);st.caption(f"Source: {item['source']} · similarity {item['similarity']:.3f} · reviewed {item['review_status']}")
elif page=='Models and Pipeline':
 st.write('The background worker analyzes changed documents and trains candidates from approved labels. Deployment is an explicit admin decision.')
 if role=='ADMIN':
  if st.button('Request training on current verified labels'):feedback(lambda:documents.request_training(uid))
 jobs=documents.jobs(uid);models=documents.models(uid)
 if jobs:st.dataframe(pd.DataFrame(jobs),hide_index=True,width='stretch')
 st.subheader('Text model versions');st.dataframe(pd.DataFrame(models),hide_index=True,width='stretch')
 if role=='ADMIN':
  mid=st.selectbox('Model to deploy or roll back to',[m['id'] for m in models if m['status']=='READY'])
  if st.button('Deploy selected validated model',type='primary'):
   feedback(lambda:documents.deploy(uid,mid));st.rerun()
 if st.button('Refresh queue status'):st.rerun()
 st.caption('At least five distinct approved current documents across two labels are required. Validation gates candidates; final test data never chooses deployment. Failed jobs preserve the active model.')
elif page=='Audit':
 with db.session() as s:
  auth.require(s,uid,{'ADMIN'});A=db.table('AuditEvent');rows=[dict(id=a.id,actor=a.actor_id,action=a.action,entity=a.entity_type,entity_id=a.entity_id,details=a.details,created_at=a.created_at) for a in s.scalars(select(A).order_by(A.id.desc()).limit(100))]
 st.dataframe(pd.DataFrame(rows),hide_index=True,width='stretch')
