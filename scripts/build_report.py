"""Update the user-edited report while preserving its text, styles and layout."""
from pathlib import Path
from docx import Document
from docx.shared import Inches
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs';S=D/'screenshots'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22) if Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf').exists() else ImageFont.load_default()
def image(n):return Image.open(S/n).convert('RGB')
def fit(im,w):return im.resize((w,round(im.height*w/im.width)),Image.Resampling.LANCZOS)
def label(canvas,xy,text):ImageDraw.Draw(canvas).text(xy,text,fill='black',font=font)
# Screenshots are cropped and arranged, never redrawn or altered.
cards=[image('report_'+n+'.jpg').crop((812,438,1144,1094)) for n in ('low','medium','high')]
canvas=Image.new('RGB',(1036,704),'white')
for k,(im,title) in enumerate(zip(cards,['(a) Low band','(b) Medium band','(c) High band'])):
 x=k*348;label(canvas,(x+4,5),title);canvas.paste(im,(x,40))
canvas.save(S/'report_health_comparison.jpg',quality=95)
review=image('report_review.jpg');accept=image('report_accept.jpg');issued=image('report_issued.jpg')
roles=[image('report_role_reviewer.jpg'),image('report_role_customer.jpg')]
canvas=Image.new('RGB',(1692,1510),'white')
for k,(im,title) in enumerate([(review,'(a) Reviewer: adjust and save'),(accept,'(b) Customer: accept reviewed premium')]):
 x=k*858;label(canvas,(x+5,5),title);canvas.paste(roles[k],(x,40));canvas.paste(im,(x,190))
label(canvas,(5,835),'(c) Reviewer: issued policy for the same quote')
canvas.paste(fit(issued.crop((0,160,834,501)),1550),(50,880))
canvas.save(S/'report_workflow_sequence.jpg',quality=95)
base=Document(D/'Report_Base.docx')
# Retain the uploaded report's existing local document-viewer screenshot.
rid=base.inline_shapes[4]._inline.graphic.graphicData.pic.blipFill.blip.embed
blob=base.part.related_parts[rid].blob
(S/'report_local_document.png').write_bytes(blob)
local=fit(image('report_local_document.png'),850)
search=fit(image('report_search.jpg').crop((510,322,850,1050)),420)
source=fit(image('report_source.jpg'),850)
h=max(45+local.height+65+source.height,45+search.height)+15
canvas=Image.new('RGB',(1300,h),'white')
label(canvas,(5,5),'(a) Local document viewer')
canvas.paste(local,(0,45))
label(canvas,(875,5),'(b) Browser keyword search')
canvas.paste(search,(875,45))
y=local.height+70;label(canvas,(5,y),'(c) Retrieved full source text');canvas.paste(source,(0,y+40))
canvas.save(S/'report_document_retrieval.jpg',quality=95)

def replace_text(index,text):
 par=base.paragraphs[index]
 # Preserve paragraph properties and the first run's formatting.
 if par.runs:
  par.runs[0].text=text
  for r in par.runs[1:]:r.text=''
 else:par.add_run(text)
def replace_picture(index,name,width):
 par=base.paragraphs[index]
 for r in list(par.runs):par._p.remove(r._r)
 par.add_run().add_picture(str(S/name),width=Inches(width))
replace_picture(28,'report_health_comparison.jpg',6.6)
replace_text(29,'Figure 1. Three fictional profiles at USD 100,000 coverage: (a) low 6.57%, USD 100/month; (b) medium 22.91%, USD 110/month; (c) high 62.80%, USD 120/month. These are source-status score bands with illustrative 0%, 10% and 20% pricing adjustments, not clinical risk categories.')
replace_text(31,'The reviewer approves, adjusts or rejects a quote with a reason. Only its customer can accept the reviewed amount; a reviewer then issues the policy within 30 days. Reviewed monthly premiums must be positive, at most USD 100,000 and limited to two decimal places.')
replace_text(32,'Submission and issuance use atomic transactions. Issuance locks the quote and creates the contract, benefit, parties, annual premium and audit events together. Failures roll back; repeated issuance returns the existing policy. The screenshots show the role-specific actions for one browser record.')
replace_picture(33,'report_workflow_sequence.jpg',6.3)
replace_text(34,'Figure 2. Browser case Q-13/P4-13: (a) Reviewer changes USD 100 to USD 95; (b) Customer accepts USD 95/month; (c) Reviewer completes issuance at USD 100,000 coverage and USD 1,140 annual premium. The role selector and available actions change between views.')
replace_text(35,'The USD 5 reduction is a fictional manual test adjustment. Browser issuance is simulated; the next page independently verifies actual database records with the same price values.')
replace_text(47,'A reviewer or administrator imports sourced UTF-8 text. Changed content creates a new version and a worker job; the worker checks integrity and records the classification and model version. An inbox watcher also detects new or changed local files.')
replace_text(48,'TF-IDF and LinearSVC classify five medical-abstract categories; separate keyword rules suggest business topics. Reviewers verify content and labels. Customers retrieve approved current documents with full text and source. Local retrieval uses TF-IDF; browser search matches keywords in twelve preloaded references. Figure 5 shows both modes and an opened search result.')
replace_text(49,'Training requires at least five distinct approved documents with verified labels in two classes. The worker adds them to 5,991 training rows and evaluates on 1,498 fixed validation rows, excluding duplicates and protected data. Candidates may lose at most 0.02 macro-F1. An administrator controls publication and rollback; failed candidates leave the active model unchanged.')
replace_picture(50,'report_document_retrieval.jpg',6.6)
replace_text(51,'Figure 5. (a) Existing local source viewer. (b) Browser search for “premium” returns “Understanding a simulated quote,” highlights the match and identifies a synthetic fixture. (c) Opening the result reveals its full text and preloaded status. Keyword match fraction 1.000 is a retrieval measure, not model confidence; browser search runs no classification or training job.')
replace_text(100,'README.md provides startup instructions; scripts/docker_smoke.py reproduces the acceptance check. The concise submission contains the report, execution guide and selected evidence. The full source includes Parts I–III, code, schema, models and tests. scripts/build_report.py preserves the user-edited Report_Base.docx and updates the report screenshots.')
base.save(D/'Li_Part4_Report.docx')
print(D/'Li_Part4_Report.docx')
