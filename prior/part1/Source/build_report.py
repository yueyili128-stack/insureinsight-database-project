"""Build the English Part I report and companion documentation."""
from pathlib import Path
import csv,json
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parent
OUT=ROOT.parent
m=json.loads((ROOT/'data/model.json').read_text()); E=m['entities']; R=m['relationships']
cases=json.loads((ROOT/'data/cases.json').read_text())
with (OUT/'Case_Coverage.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['Module','Slide','Scenario','Representation']);w.writeheader();w.writerows(cases)

mapping=[
 ('Account and GroupMaster Flex account structures','Account, AccountRelation','Kept as canonical accounts and typed master links.'),
 ('BillingAccount and account billing links','BillingAccount, AccountBilling','M:N destinations retain line of business and employee class.'),
 ('Account administrators and roles','AccountAdmin, AccountAdminAssignment','Role values retained on dated assignment rows.'),
 ('Account members and account aliases','AccountMember, AccountAlias','Employment history and immutable original source payloads retained.'),
 ('Associate and WritingNumber','Associate, WritingNumber','Stable surrogate identities replace descriptive composite identifiers.'),
 ('State license authorization','License','Compact writing-number authorization rows; repeated legal-license facts must agree.'),
 ('ManagerContract and coordinate commission chain','ManagerContract, AccountAssociate','Versioned parent links implement SitCode 0 and side deals.'),
 ('Associate broker recruiter links','AssociateRelation','Typed directed M:N relationships.'),
 ('Premium management contract allocation','Commission','Premium-to-SitCode allocation preserves the commission chain.'),
 ('Coordinate geographical production chain','ProductionCredit','Dated geographic level and unit-parent allocation snapshots; separate geographic catalog deferred.'),
 ('Customer and CustomerRelation','Customer, CustomerRelation','Persons, organizations and trusts; stable party IDs and typed links.'),
 ('ContractingPartyInRole and benefit party links','ContractParty, BenefitParty','Contract owner/payer separate from benefit-level insured/beneficiary.'),
 ('Customer to associate commission beneficiaries','CommissionInheritance','Direct M:N link; heirs need not become associates.'),
 ('Product line series plan and rider','ProductPlan, ContractBenefit','Product/series folded into plan; rider catalog folded into benefit instance.'),
 ('Contract benefit and premium','Contract, ContractBenefit, ContractPremium','Preserved 1:N:N chain and dated selling attribution.'),
 ('Customer address alias and image catalogs','Customer.postal_address','Current address folded into Customer; independent address history, customer alias and image catalogs deferred.'),
 ('Payments invoices remittances financial institutions','Outside current boundary','Separate transaction-processing extension; not used by slides 6-9 cases.'),
 ('Claims and claim participants','Outside current boundary','Deferred workflow; condition observations are not claims.'),
 ('Contest reference data','Outside current boundary','Production attribution retained; contest definitions and contest-specific scores deferred.'),
 ('Health survey workflow','PatientHealthSurvey, ChronicDiseaseRecord, HealthAssessment','Three explicit extensions for Parts II-IV; not claimed to be original blueprint entities.')]
with (OUT/'Blueprint_Mapping.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Blueprint structure','Proposed representation','Scope or transformation']);w.writerows(mapping)
with (OUT/'Relationships.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Parent','Child','Child FK columns','Parent key columns','Parents per child','Children per parent'])
 for r in R:w.writerow([r['parent'],r['child'],', '.join(r['columns']),', '.join(r['target']),'0..1' if r['optional'] else '1','0..*'])

d=Document(); sec=d.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=Inches(.65);sec.bottom_margin=Inches(.65)
sec.left_margin=Inches(.7);sec.right_margin=Inches(.7)
normal=d.styles['Normal']; normal.font.name='Calibri';normal.font.size=Pt(10)
normal.paragraph_format.space_after=Pt(5)
normal.paragraph_format.line_spacing=1.06
for sn,sz in [('Title',24),('Heading 1',16),('Heading 2',11)]:
 s=d.styles[sn];s.font.name='Calibri';s.font.size=Pt(sz);s.font.color.rgb=RGBColor(0,0,0)
 s.paragraph_format.space_before=Pt(8);s.paragraph_format.space_after=Pt(5)
footer=sec.footer.paragraphs[0];footer.alignment=2
r=footer.add_run('NYU Database Systems | Part I | ');r.font.size=Pt(8)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
d.core_properties.title='Insurance Enterprise Data Model and Health Assessment Extension'
d.core_properties.author='Yueyi Li'
def p(s):d.add_paragraph(s)
def h(s):d.add_heading(s,1)
def sub(s):d.add_heading(s,2)
def page(title):d.add_page_break();h(title)
def table(headers,rows,size=9):
 t=d.add_table(rows=1, cols=len(headers));t.style='Light Shading Accent 1'
 for c,s in zip(t.rows[0].cells,headers):c.text=s
 trPr=t.rows[0]._tr.get_or_add_trPr();repeat=OxmlElement('w:tblHeader');trPr.append(repeat)
 for row in rows:
  cs=t.add_row().cells
  for c,s in zip(cs,row):c.text=str(s)
 for row in t.rows:
  pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
  for c in row.cells:
   for pa in c.paragraphs:
    pa.paragraph_format.space_after=Pt(3)
    for run in pa.runs:run.font.size=Pt(size)
 return t
def catalog(names):
 for n in names:
  e=E[n];sub(n)
  p(e['purpose'])
  attrs=[]
  for f in e['fields']:
   pk=' PK' if f['name'] in e['primary_key'] else ''
   fk=' FK' if any(r['child']==n and f['name'] in r['columns'] for r in R) else ''
   attrs.append(f["name"]+pk+fk+(' ?' if f['nullable'] else ''))
  pa=d.add_paragraph('Attributes: '+', '.join(attrs)+'.');pa.paragraph_format.space_after=Pt(4)
  for run in pa.runs:run.font.size=Pt(9)
def case_table(modules):
 rows=[(r['Scenario'],r['Slide'],r['Representation']) for r in cases if r['Module'] in modules]
 t=table(['Scenario','Slide','Design witness'],rows,8.8)
 t.autofit=False
 widths=[2.05,.65,4.4]
 for col,width in zip(t.columns,widths): col.width=Inches(width)
 for row in t.rows:
  for cell,width in zip(row.cells,widths): cell.width=Inches(width)

d.add_heading('Insurance Enterprise Data Model',0)
d.add_heading('Project Part I Modeling',1)
p('Yueyi Li | CSCI-GA.2433-001 | NYU Courant\nInstructor Jean-Claude Franchitti | Due November 12, 2026')
h('1 Purpose and model boundary')
p('This model integrates the insurance accounts, sales associates, contracts and customer roles described in the Project Support Material. It preserves the required many-to-many relationships and temporal history, and adds a small health-survey extension so later project parts can record model assessments against operational customer data.')
p('The deliverable contains 28 entities, 200 attributes and 38 foreign-key constraints. Twenty-five entities form the insurance core; PatientHealthSurvey, ChronicDiseaseRecord and HealthAssessment are explicit extensions. The four modules organize the case studies; they are not four physical databases.')
table(['Module','Entities','Scope'],[
 ('Account','8','Canonical employers, billing routes, administrators, members and aliases'),
 ('Associate','8','Writing numbers, authorization, SitCodes, commissions and production credit'),
 ('Contract','4','Product plans, policies, benefits and premium components'),
 ('Customer','8','Parties and roles, commission heirs, surveys, outcomes and assessments')])
sub('Diagram and dictionary notation')
p('ER_Model.drawio is the native editable diagrams.net model. ER_Model.pdf is the complete vector export. PK denotes a primary key, FK a foreign key, and ? a nullable field. Each referencing row has exactly one parent, or zero or one when its FK is optional. A parent may have zero or many referencing rows. All links are non-identifying because child entities have independent surrogate keys. Active-contract minimum participation is a business rule, not the draft-state minimum shown on the diagram.')
p('Account uses the composite PK (company_code, account_id); all other entities use id. Data_Dictionary.csv specifies every field type, nullability, complete composite FK group, alternate key, purpose and entity rule. Relationships.csv lists all 38 FK cardinalities. Generic logical text and decimal types will be refined in Part II.')

page('2 Account entity catalog')
catalog([n for n,e in E.items() if e['group']=='Account'])

page('3 Associate entity catalog')
catalog([n for n,e in E.items() if e['group']=='Associate'])

page('4 Contract entity catalog and identity rules')
catalog([n for n,e in E.items() if e['group']=='Contract'])
sub('Company scoped identity')
p('Account additionally has a unique normalized (company_code, account_name, postal_address) business key. Canonicalize whitespace, case and address format before enforcing that key. Two identical XYZ business identities are permitted in COL and NY, but not twice within COL. Every account FK includes both PK columns. An individual Contract may leave account_id null while retaining its mandatory company_code. A contract origin_membership_id, when supplied, must refer to the same employer account.')
sub('Coverage and selling attribution')
p('One active Contract requires one or more ContractBenefits, and each active benefit requires one or more ContractPremiums. Draft rows may temporarily have no children. A premium stores its original selling ManagerContract version. John\'s original premium remains after Luis adds spouse coverage and Adi adds twin coverage. A new servicing assignment does not rewrite previous sales.')
sub('Party roles and allocations')
p('ContractParty distinguishes OWNER from PAYER. BenefitParty distinguishes INSURED, PARTICIPANT and BENEFICIARY at benefit level. Family relationships do not confer coverage. Where applicable, beneficiary shares total 100 percent per benefit and beneficiary class. Inherited commission shares total 100 percent per deceased associate for each effective interval. Commission upline rates need not sum to 100 percent.')
sub('Product scope')
p('Product line and series are folded into ProductPlan; its alternate key is (line_of_business, series_name, plan_code). ContractBenefit holds the rider name for an instantiated rider. Plan/rider compatibility remains a validation obligation; a full rider catalog can be introduced during logical optimization.')

page('5 Customer and health entity catalog')
catalog([n for n,e in E.items() if e['group']=='Customer'])

page('6 Temporal rules and design amendments')
rules=[
 ('Effective history','Use half-open [effective_start, effective_end) intervals; a null end is open ended. Require end > start. Membership retains at least 13 months, and older episodes while referenced by policies or audit. Rehire creates another episode; simultaneous employers are valid. Leaving employment never deletes or terminates a retained policy.'),
 ('Source consolidation','AccountAlias retains the full immutable original payload with source_system, source_record_key and source_version. A distinct duplicate source row is retained. Repeat delivery of the same key/version is idempotent. Source-system names do not by themselves establish CompanyCode; merge only compatible canonical identities.'),
 ('Licenses and sales','License is a compact writing-number authorization row, not a separate legal-license master. A legal license used by multiple writing numbers produces repeated authorization rows whose legal facts must agree. Validate company, state, line of business and date at sale. Part II may normalize a License master and authorization bridge.'),
 ('Independent attribution','ManagerContract uses dated parent links for SitCode 0 and side-deal chains. ProductionCredit keeps an independent snapshot of geographic level, unit and parent unit for the premium period. Both hierarchies must be consistent and acyclic; snapshot rows for the same unit/period must agree. Changing a side-deal commission chain does not change geographical credit.'),
 ('Persons and health history','Customer includes PERSON, ORGANIZATION and TRUST; only PERSON may submit a health survey. Survey inputs are dated snapshots. Condition status has explicit PRESENT, ABSENT and UNKNOWN values, with source evidence. Missing disease records never imply healthy. Assessments are append-only outputs, separate from observed outcomes.'),
 ('Training target and time','Use one explicitly defined target condition. Compute age at survey time and align outcome evidence to that survey with a defined window. A concurrent classification label is not a future-onset prediction. Split later training/evaluation by customer and, when appropriate, time, to avoid repeated-customer leakage.'),
 ('Model lineage','Each HealthAssessment stores the survey, target, probability in [0,1], tier thresholds, feature schema and immutable model identifier/URI. Part II can normalize ModelVersion metadata. Assessment results neither create a diagnosis nor directly change ContractPremium.'),
 ('Implementation boundary','Keys, mandatory fields and FK structure can be checked mechanically. Temporal overlap, role participation, legal-license synchronization, cross-table company agreement, hierarchy cycles, allocation totals, person eligibility and health label alignment require transaction-level checks or triggers during physical implementation.')]
for title,body in rules:sub(title);p(body)
sub('Design decisions')
p('Stable customer IDs replace name/birth-date identity keys. CommissionInheritance links associates directly to customer heirs, so heirs are not misclassified as sales personnel. BenefitParty directly identifies covered people and beneficiaries. Assessments are persisted with model lineage, and unknown condition status is preserved.')

page('7 Account case verification')
p('The following are logical design witnesses for the supplied cases, not claims that an operational application has already been deployed. Cases are identified by descriptive names; the Slide column gives the corresponding course slide. Health extension checks are identified as Extension. The detailed case register is Case_Coverage.csv.')
case_table(['Account'])

page('8 Associate contract and customer case verification')
case_table(['Associate','Contract'])
sub('Customer cases')
case_table(['Customer'])

page('9 Blueprint mapping verification and continuation')
sub('Blueprint correspondence and declared reductions')
table(['Blueprint family','Representation and boundary'],[
 ('Account and administration','Account, BillingAccount and dated junctions retain all slide 6 cases.'),
 ('Associate and coordinate chains','WritingNumber, License and ManagerContract preserve sale authorization and commission chains; ProductionCredit preserves geographic allocation snapshots.'),
 ('Customer and parties','Customer, relationship and party-role entities retain trusts, coverage assignments and commission heirs.'),
 ('Product and contract','ProductPlan folds product and series; benefits fold rider descriptions. Contract to Benefit to Premium remains 1:N:N.'),
 ('Peripheral transaction domains','Claims, invoices, remittances, financial institutions, contest catalogs and separate image/address catalogs are deferred. They can be added without changing party or policy identity.'),
 ('Health extension','Three additional entities provide a recorded workflow and do not replace any required insurance relationship.')],9)
p('Blueprint_Mapping.csv records 20 retained, folded and deferred mappings. Scope centers on the four case groups rather than every peripheral box in the blueprint.')
sub('Additional health cases')
case_table(['Health extension'])
sub('Validation performed')
p('Source/validate.py checks XML, counts, geometry, connector clearance, PDF labels, key compilation and referential integrity. Fixtures verify company-scoped account identity, independent AL commission and GA credit, repeat surveys/assessments and orphan rejection. Section 6 states the remaining implementation obligations.')
sub('Continuation through Parts II to IV')
p('Part II will refine the schema and add ModelVersion and SourceDocument metadata with provenance. A lifestyle CSV is structured data; collect permitted narrative documents and define their extraction, audit or modeling use. Part III will deploy the database and evaluate one condition classifier. Part IV will implement survey submission, assessment write-back, a reviewer screen and controlled retraining. Deployment and model accuracy are later deliverables.')
for container in [d.styles.element, d.element]:
 for border in list(container.xpath('.//w:pBdr')): border.getparent().remove(border)
d.save(OUT/'Assignment_Report.docx')
(OUT/'README.md').write_text('''# Insurance EDA Project Part I

28 entities | 200 attributes | 38 FK constraints | four case modules

## Open and review
- ER_Model.drawio: native editable model; open in diagrams.net with File > Open From > Device.
- ER_Model.pdf / ER_Model.png: complete diagram exports.
- Assignment_Report.docx: English report with entity catalog, rules, case verification, scope.
- Data_Dictionary.csv: all attributes, nullability, keys and rules.
- Relationships.csv: all FK groups and cardinalities.
- Case_Coverage.csv: 29 required design witnesses plus three health extension cases.
- Blueprint_Mapping.csv: retained, folded and deferred blueprint families.

## Scope
The four-case insurance core has 25 entities. Three Customer-module extensions support the health/lifestyle workflow: PatientHealthSurvey, ChronicDiseaseRecord and HealthAssessment. This version supersedes the earlier 25/26/33-entity alternatives for this direction. ServiceRequest is not included because the selected application is now the health-survey workflow.

Later stages must add actual unstructured sources and lineage; structured health-survey CSV files alone do not satisfy that requirement. No clinical accuracy, production deployment or insurance pricing validity is claimed.

## Rebuild
See Source/README.md. The archive name Li_p1_su26.zip follows the supplied Part I naming pattern for an individual submission. Add a teammate surname if applicable and check the report author details before submission.
''')
(ROOT/'README.md').write_text('''# Reproducible source

Install dependencies: python -m pip install -r requirements.txt
From this directory:
1. python build.py
2. python build_report.py
3. python validate.py

The authoritative schema is data/model.json. build.py generates the native draw.io XML, PDF, PNG and dictionary in the parent directory. build_report.py regenerates the report and documentation. validate.py performs structural checks and selected business fixtures; it does not implement every temporal business rule.

adapt_model.py records the health extension transformation and is optional because model.json already includes it. Do not run it after custom edits to the three health entities, as it resets their definitions. manual_layout.py routes links around entity interiors; render_model.py shares geometry between draw.io and PDF. The draw.io file has editable entity cells, attributes and relationship connectors, rather than an embedded bitmap.
''')
(ROOT/'requirements.txt').write_text('reportlab\nlxml\nPyMuPDF\npypdf\npython-docx\n')
print('Report and companion documents generated.')
