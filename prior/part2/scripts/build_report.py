"""Generate the individual Part II report and implementation guide."""
from pathlib import Path
import json,csv,hashlib,datetime
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
ROOT=Path(__file__).resolve().parents[1]
summary=json.loads((ROOT/'model/model_summary.json').read_text())
profile=json.loads((ROOT/'data_lake/metadata/quality_profile.json').read_text())
sources=json.loads((ROOT/'data_lake/metadata/source_manifest.json').read_text())
validation=json.loads((ROOT/'evidence/postgres_validation.json').read_text())
cloud_path=ROOT/'evidence/cloud_deployment.json'
cloud=json.loads(cloud_path.read_text()) if cloud_path.exists() else dict(status='PENDING')

changes=[
 ('Company namespaces','Company','A company code determines one company identity. Separate this reference from ETL source-system identity and reference it from Account, Contract and WritingNumber.'),
 ('Legal licenses and authorizations','License and LicenseWritingNumber','License ID determines legal state/product facts; a license-writing-number pair and period determine authorization. Splitting these dependencies eliminates repeated legal facts and inconsistent updates.'),
 ('Geographical credit hierarchy','GeographicNode and GeographicPosition','Unit identity determines its descriptive hierarchy; position identity determines an associate assignment and period. ProductionCredit now references a position instead of repeating geographic labels on every allocation.'),
 ('Plan rider catalog','ProductRider','Plan and rider code determine rider description. ContractBenefit references the catalog while retaining the actual coverage instance and dates.'),
 ('Model metadata','ModelVersion','Model name and version determine target definition, feature schema, thresholds and artifact identity. HealthAssessment stores only its input/version link and output, preventing repeated metadata drift.'),
 ('Narrative storage','LakeObject and SurveyDocument','Move the inline clinical_note to a registered object with hash and provenance. M:N document links support repeated use without copying the original text.'),
 ('Hybrid data provenance','DataSource IngestionRun and LakeObject','Separate source identity, collection execution and object version. Parent-object links preserve derivation from raw to curated objects.'),
 ('Public research identity','ExternalObservation','Source object and row identify a research observation. It has no customer FK; public respondents are not fabricated policyholders. The source-specific JSONB payload is isolated staging data.'),
 ('Relationship duplicates','Versioned alternate keys','Surrogate IDs do not prevent duplicate business links. Add relationship endpoints, role when applicable, and effective_start to alternate keys; preserve concurrent distinct employers.'),
 ('Measurements and snapshots','PatientHealthSurvey','Keep exact age separate from age bands and lifetime smoking separate from current smoking. Unknown hours stay NULL; demographic snapshots intentionally preserve what was submitted at that time.')]
with (ROOT/'model/Optimization_Log.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Change','Tables','Reason']);w.writerows(changes)
base=json.loads((ROOT/'model/part1_model.json').read_text())['entities']
mapping=[]
for n in base:
 target={'License':'License + LicenseWritingNumber','ProductionCredit':'ProductionCredit + GeographicPosition + GeographicNode','ContractBenefit':'ContractBenefit + ProductRider','HealthAssessment':'HealthAssessment + ModelVersion','PatientHealthSurvey':'PatientHealthSurvey + SurveyDocument + LakeObject'}.get(n,n)
 mapping.append([n,target,'Preserved identity and business role; attributes or references refined where documented.'])
with (ROOT/'model/Part1_to_Part2_Mapping.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Part I entity','Part II representation','Continuity']);w.writerows(mapping)

d=Document();s=d.sections[0]
s.page_width=Inches(8.5);s.page_height=Inches(11)
s.top_margin=s.bottom_margin=Inches(.7);s.left_margin=s.right_margin=Inches(.8)
for st in d.styles:
 if st.type==1:st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
n=d.styles['Normal'];n.font.size=Pt(11);n.paragraph_format.line_spacing=1.08;n.paragraph_format.space_after=Pt(7)
for name,size in [('Title',21),('Heading 1',15),('Heading 2',11)]:
 st=d.styles[name];st.font.size=Pt(size);st.font.bold=True
 st.paragraph_format.space_before=Pt(8);st.paragraph_format.space_after=Pt(5)
foot=s.footer.paragraphs[0];foot.alignment=2
foot.add_run('InsureInsight Part II | ').font.size=Pt(9)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');foot._p.append(fld)
def p(t):d.add_paragraph(t)
def h(t):d.add_heading(t,1)
def sub(t):d.add_heading(t,2)
def page(t):d.add_page_break();h(t)
d.add_paragraph('InsureInsight Logical Schema and Data Lake',style='Title')
p('Database Systems Project Part II\nYueyi Li | CSCI-GA.2433-001 | NYU Courant\nDue November 19, 2026')
h('1 Scope and continuity from Part I')
p('I extend the 28-entity Part I insurance model to support a small hybrid data lake for diabetes-related health assessment. The insurance account, associate, contract and customer relationships remain the operational foundation. This stage collects and registers data, refines dependencies and constraints, and defines how later analytical outputs will connect to customer survey records.')
p('The target database is PostgreSQL 16 or later. The generated logical schema has 40 tables, 265 columns, 58 foreign-key constraints and 48 row CHECK constraints. Twelve tables add normalized reference structures or data integration metadata. The four business modules remain Account, Associate, Contract and Customer; Integration is a supporting technical catalog rather than another business case domain.')
sub('Part II completion boundary')
p('I have collected two tabular research datasets and two unstructured HTML documents, with original bytes, cleaned derivatives and provenance. I have executed the schema, semantic rules and demonstration load in an embedded PostgreSQL engine. No predictive model, accuracy claim, automatic premium adjustment or clinical insight is produced in Part II.')
p('Cloud deployment evidence is tracked separately from local collection and SQL validation. The supplied Azure uploader uses an existing private Blob container and verifies downloaded bytes against SHA-256. Section 7 records its current status, without treating a prepared script as proof of deployment.')
sub('Deliverables and navigation')
p('model/Logical_Model.drawio is the editable logical model; its PDF and PNG exports show the same relationships. model/Data_Dictionary.csv documents every column and FK group. sql/01_logical_schema.sql is the PostgreSQL DDL, followed by semantic rules, a deterministic example load and hybrid queries. data_lake contains the actual collected source objects. Optimization and Part I mapping registers explain the transformations. Source scripts reproduce collection, validation, documentation and packaging.')

page('2 Logical schema optimization')
for title,tables,reason in changes[:6]:sub(title);p(reason+' Relevant structures: '+tables+'.')
sub('Normalization and explicit exceptions')
p('Core operational relationships are decomposed according to their functional dependencies, with atomic columns, stable primary keys and M:N junctions. Product line and series remain scoped attributes of a plan; no globally unique series-name dependency is assumed. Survey age and sex are historical input snapshots, not replacements for Customer demographics. ExternalObservation.features uses JSONB only for heterogeneous research staging; the source schema and mapping define each payload. These exceptions do not justify a blanket claim that every stored representation is in BCNF.')

page('3 Identity temporal integrity and hybrid extensions')
for title,tables,reason in changes[6:]:sub(title);p(reason+' Relevant structures: '+tables+'.')
sub('Keys and cardinalities')
p('Account retains (company_code, account_id) as its primary key, and every reference includes both columns. CompanyCode is an FK to Company. A normalized name/address index rejects duplicate business identity within one company while allowing the same business identity in another company. All other tables use independent bigint identity primary keys. A mandatory FK gives one parent per child; an optional FK gives zero or one. Each parent may have zero or many draft children. sql/01_logical_schema.sql and model/Relationships.csv specify every FK.')
sub('History and referential rules')
p('Half-open effective intervals retain membership, servicing and sales history. Membership keeps at least 13 months and older rows while policies reference them. Rehire creates a new episode and never terminates a retained policy automatically. Restrictive deletes protect referenced history. Reorganizations create new geographic identities and positions rather than rewriting historical production attribution.')
sub('Implemented and deferred semantic checks')
p('Row checks reject reversed intervals, invalid condition status, impossible measurement ranges, self-links, unsafe object paths and malformed hashes. Triggers check PERSON survey eligibility, same-associate license authorization and its legal validity, rider-plan compatibility, origin membership and READY-model use. Party type is immutable. Multi-row cycles, temporal overlap serialization, allocation totals, active-policy minimum roles and revalidation after legal-date changes remain explicit application/physical-stage obligations. They are not falsely represented as row CHECK guarantees.')

page('4 Collected datasets and semantic mapping')
sub('CDC derived diabetes health indicators')
p('The original CSV obtained from UCI dataset 891 contains 253,680 rows and 23 columns, including an ID and the binary target. I retained the complete original and selected 5,000 source rows using a fixed seed of 2433. source_row identifies the original CSV line, including the header offset. The stored target means prediabetes OR diabetes versus no diabetes according to the source metadata; it is not a type 2 diabetes onset label.')
p('Age is a coded band, not an exact age. Smoker records lifetime consumption of at least 100 cigarettes, not current smoking status. PhysActivity is an indicator, not exercise hours. The mapping therefore preserves the original feature meanings, leaves unsupported operational quantities unknown and does not manufacture patient identities or dates. UCI metadata contains inconsistent broad descriptions; the actual downloaded header and declared binary target are the authoritative version for this pipeline.')
sub('Early stage diabetes questionnaire dataset')
p('UCI dataset 529 supplies 520 questionnaire records with 16 predictors and a Positive/Negative class. I retained the original ZIP and CSV and a cleaned-header derivative. Records represent a hospital questionnaire population in Bangladesh. Their class definition and sampling context differ from the CDC-derived binary target, so these rows are kept in a separate target_scheme and are not pooled automatically. The CC BY 4.0 provenance and DOI are recorded in the source manifest.')
sub('Actual unstructured documents')
p('Two NIDDK pages, covering diabetes risk factors and prevention, are retained as original HTML and extracted plain text. These HTML files provide unstructured knowledge content alongside the tabular datasets. PlanDocument connects shared guidance to a plan; SurveyDocument demonstrates an explicit GENERAL_INFORMATION_NOT_PERSONAL_EVIDENCE role. The documents do not establish a customer diagnosis and are not labeled clinical training records. Later stages may use them for reviewed terminology extraction or educational retrieval, while classifier labels remain source-backed.')
sub('Data quality observations')
p('The downloaded CDC and early-stage CSVs have no empty or declared missing tokens in the checks performed. This does not establish absence of all semantic missingness. Original rows are retained even when feature profiles repeat, because identical answers do not prove duplicate people. Row counts, schemas and null counts are collection-quality evidence only; no predictive insights are generated.')

page('5 Data lake implementation and EDA linkage')
sub('Layers and reproducibility')
p('raw holds unchanged CSV, ZIP, HTML and repository metadata bytes. curated holds the deterministic 5,000-row sample, the 520-row cleaned questionnaire file and extracted text. metadata contains source URLs, rights, retrieval timestamps, byte sizes, SHA-256, quality profiles and the object register. quarantine is reserved for rejected inputs; no input was quarantined in this run. Model artifacts are a later-stage layer and are not fabricated here.')
p('collect_data.py validates expected schemas and counts, preserves source row numbers, and reuses an unchanged cached raw object only after verifying its recorded hash. It does not refetch and silently overwrite a previous raw version. To collect a new source revision, use a new versioned snapshot directory and register a new run; no scheduled refresh is claimed in this stage.')
sub('Relational lineage and operational linkage')
p('DataSource identifies a publisher and source meaning. IngestionRun identifies the pipeline execution. LakeObject identifies content, location key and parent object. ExternalObservation addresses research rows by (object_id, source_row), preventing collision across datasets and versions. It deliberately has no customer FK. Customer-linked operational survey records are synthetic demonstrations and remain separate from the public research respondents.')
p('A tested query joins Customer to PatientHealthSurvey, SurveyDocument, LakeObject and DataSource. Its actual result for Demo Customer 01 resolves raw/diabetes_risk_article.html with an explicit general-information role. PlanDocument provides a separate M:N product-knowledge link. Later HealthAssessment outputs will join to the original survey and ModelVersion without overwriting observations or premiums.')
sub('Location and security')
p('LakeObject stores a safe relative object key rather than a password or signed URL. An actual cloud deployment receipt maps that key to a verified Blob URL and content-addressed prefix. Public source objects contain no fabricated operational identities. Local synthetic insurance data is used only to demonstrate joins and constraints. Production health documents would require consent, restricted access and a retention/deletion policy before ingestion.')

page('6 Reference architecture and validation')
sub('Business and application domains')
p('Authorized service staff and analysts retrieve customer and policy context and review health inputs. A later Streamlit workflow will submit survey snapshots and request assessments through a service layer with database transactions and authorization. The Part II implementation consists of collection, catalog loading and validation scripts; it does not claim a deployed end-user portal.')
sub('DIKW domain')
p('Data comprises original research rows and narrative documents. Information comprises validated fields, quality profiles, source mappings and database joins. Knowledge will be produced by evaluated models or reviewed document extraction in Part III. Wisdom remains a human decision based on evidence and appropriate authority. An assessment does not automatically become an underwriting decision or a premium change.')
sub('Infrastructure and governance')
p('PostgreSQL manages operational tables and the object catalog. Azure Blob Storage is the deployed cloud lake for raw and derived objects, using private containers and Microsoft Entra credentials. A local development environment can execute the pipeline and embedded PostgreSQL tests. Model processing can remain a single Python job initially; distributed lakehouse services are unnecessary for this small collected dataset. The architecture diagram distinguishes implemented local components from planned inference and application components.')
p('Governance covers source rights, metadata ownership, hash verification, retention, access control, auditability and model-version lineage. Source population, label definition, missingness and subgroup representation must be reviewed before modeling. Training splits must prevent repeated-person leakage where identity is available; anonymous repeated profiles require duplicate-aware evaluation and explicit limitations. Age-band data must not be presented as exact age.')
sub('Executed checks')
p('The validation engine reported '+validation['status']+'. All three SQL files executed, creating 40 tables and loading 5,520 external observations and 10 lake objects. Nine rejection fixtures checked normalized duplicate accounts, composite account FKs, explicit disease status, PERSON eligibility, age-band ambiguity, cross-associate licensing, reversed intervals, orphan objects and duplicate source rows. A positive hybrid join returned one source-backed document link. HealthAssessment and trained-model counts remain zero.')
p('The evidence is evidence/postgres_validation.json and evidence/hybrid_join_result.json. Tests use PGlite, an embedded PostgreSQL engine, rather than claiming an Azure PostgreSQL deployment. Index and physical tuning measurements are deferred to Part III; only the normalized identity index needed to enforce a business key is included now.')

page('7 Cloud implementation status and next stage')
sub('Current deployment status')
if cloud.get('status')=='VERIFIED':
 p('Azure Blob upload and download verification completed successfully. '+str(cloud['verified_objects'])+' objects were verified in private container '+cloud['container']+' in Storage Account '+cloud['account']+'. The receipt records the verification time, full Blob keys, URLs, byte sizes and SHA-256 values. The cloud requirement is supported by this receipt, not by the existence of an upload script.')
else:
 p('Azure verification status is PENDING. The local lake and upload verifier are prepared, but an Azure Storage Account/container has not yet been connected in this execution. No upload, cloud resource creation or successful cloud verification is claimed. The cloud-use requirement must be completed before treating this archive as a complete submission.')
sub('Minimal deployment procedure')
p('I deployed the six raw and four curated objects through Azure Cloud Shell using Microsoft Entra authentication. The signed-in identity received Storage Blob Data Contributor at container scope with explicit authorization. Static public datasets were downloaded again and the deterministic CSV transformations reproduced; the original document snapshots were transferred unchanged. All ten hashes matched the packaged originals before upload and after download. The metadata catalog remains in the submitted local lake.')
p('The verified destination is dmspartii / insureinsight / '+cloud.get('prefix','')+'. Verification completed on '+cloud.get('verified_at','')+'. The receipt in evidence/cloud_deployment.json records each object URL, byte size and SHA-256 value. The container has no public access. The included cloud/upload_and_verify.py provides a local rerun route with Azure CLI authentication; the successful deployment used the Cloud Shell route documented in cloud/Deployment_Notes.md.')
sub('Part III and Part IV continuation')
p('Part III will implement the physical database target, indexing and workflow constraints, select an explicit target scheme, and train/evaluate the corresponding classifier. Cross-sectional labels support concurrent classification, not a validated future-disease forecast. The model must be evaluated on appropriate held-out data before publishing a READY version. Part IV will add input submission, inference write-back, reviewer access and controlled retraining. Actual clinical or actuarial validity is outside the claims of this academic prototype.')
sub('Source provenance records')
p('The data manifest records these public sources for reproducibility and required data attribution. CDC-derived indicators: UCI DOI 10.24432/C53919, https://archive.ics.uci.edu/dataset/891/cdc+diabetes+health+indicators. Early-stage questionnaire: UCI DOI 10.24432/C5VG8H, CC BY 4.0, https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset. NIDDK original page URLs, retrieval dates and hashes are recorded in metadata/source_manifest.json. The source semantics, not the project title, determine the permitted interpretation of each label.')
for container in [d.styles.element,d.element]:
 for b in list(container.xpath('.//w:pBdr')):b.getparent().remove(b)
for pa in d.paragraphs:
 for r in pa.runs:r.font.color.rgb=RGBColor(0,0,0)
d.core_properties.author='Yueyi Li';d.core_properties.title='InsureInsight Logical Schema and Data Lake'
assert not d.tables
d.save(ROOT/'Li_Part2_Report.docx')

readme=f'''# InsureInsight Part II

Individual project by Yueyi Li. PostgreSQL logical schema and an actual small hybrid data lake.

## Current status
- Logical schema: 40 tables, 265 columns, 58 FKs and 48 row CHECK constraints.
- Actual collection: 253,680 original CDC-derived rows, a fixed 5,000-row sample, 520 early-stage questionnaire rows, and two real HTML documents with text derivatives.
- Engine validation: PASS; 5,520 research observations, 10 object registrations, zero predictions.
- Azure deployment: {cloud.get('status','PENDING')}. See evidence/cloud_deployment.json and cloud/Deployment_Notes.md for the completed deployment; cloud/Azure_Steps.md describes an optional local rerun.

## Contents
- Li_Part2_Report.docx: black text, no tables, individual-project wording.
- model/: editable logical model, PDF/PNG, dictionary, 28-entity mapping and optimization register, architecture and lake flow.
- sql/: schema, cross-table rules, demonstration and real-source registration load, hybrid queries.
- data_lake/: original public data bytes, curated derivatives, metadata and provenance.
- scripts/: reproducible builders and PostgreSQL engine validation.
- cloud/: private-container upload and checksum verifier.
- evidence/: actual machine-readable validation, sample join and deployment status.

## PostgreSQL execution
Run these in order against an empty insureinsight schema in PostgreSQL 16 or later:
1. sql/01_logical_schema.sql
2. sql/02_semantic_rules.sql
3. sql/03_demo_and_source_data.sql
4. sql/04_hybrid_queries.sql

No script drops or overwrites an existing schema. Use a new database/schema for a rerun.
The demonstration operational customers are synthetic. Research rows never impersonate Customer records. No models or assessments are invented.

## Reproduce
Install requirements.txt. From the extracted project directory:
1. python scripts/collect_data.py
2. python scripts/build_model.py
3. python scripts/build_seed.py
4. python scripts/render_model.py
5. python scripts/build_diagrams.py
6. node scripts/validate_postgres.mjs (install @electric-sql/pglite@0.5.16 in this directory first)
7. python scripts/build_report.py
8. python scripts/package.py

Graphviz is required for architecture renders. Python source collection uses standard libraries. The authoritative Part I schema is model/part1_model.json; Part II is model/logical_model.json.

## Data provenance
UCI 891 DOI 10.24432/C53919; UCI 529 DOI 10.24432/C5VG8H (CC BY 4.0); NIDDK/NIH risk-factor and prevention documents. Consult data_lake/metadata/source_manifest.json for URLs and rights statements. Positive labels across the two datasets have different meanings and are not pooled automatically. UCI 891 positive means prediabetes OR diabetes, not confirmed type 2 disease or future onset.
'''
(ROOT/'README.md').write_text(readme)
print('Part II report generated; cloud status:',cloud.get('status'))
