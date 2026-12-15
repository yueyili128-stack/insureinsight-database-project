"""Render technical architecture and lake lineage diagrams with editable DOT sources."""
from pathlib import Path
import subprocess,fitz,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'model'
graphs={
'Reference_Architecture':r'''digraph Architecture {
 graph [rankdir=TB,bgcolor=white,pad=0.3,nodesep=0.5,ranksep=0.7];
 node [shape=box,style="rounded",fontname=Helvetica,fontsize=11,margin="0.18,0.12",color="#333333"];
 edge [fontname=Helvetica,fontsize=9,color="#555555"];
 public [label="Public research data\nUCI datasets and NIH documents"];
 intake [label="Customer survey intake\nApplication in Part IV",style="rounded,dashed"];
 ingest [label="Collection and validation\nChecksums, provenance, schema checks"];
 raw [label="Raw and curated object lake\nLocal bytes collected\nAzure upload pending verification"];
 db [label="PostgreSQL logical schema\nInsurance records and lake catalog\nValidated in embedded PostgreSQL"];
 ml [label="Part III classifier\nVersioned inputs and evaluation",style="rounded,dashed"];
 review [label="Authorized reviewer\nAssessment history and evidence\nNo automatic premium update",style="rounded,dashed"];
 public -> ingest; ingest -> raw [label="immutable objects"]; ingest -> db [label="metadata and research rows"];
 intake -> db [label="dated survey"];
 raw -> ml [label="permitted features and documents",style=dashed];
 db -> ml [label="surveys and target definitions",style=dashed];
 ml -> db [label="future assessment write-back",style=dashed];
 db -> review [label="operational and lineage joins",style=dashed];
 raw -> db [label="object keys and SHA-256"];
}''',
'Data_Lake_Flow':r'''digraph Lake {
 graph [rankdir=TB,bgcolor=white,pad=0.3,nodesep=0.45,ranksep=0.65];
 node [shape=box,fontname=Helvetica,fontsize=11,margin="0.18,0.12",color="#333333"];
 edge [fontname=Helvetica,fontsize=9,color="#555555"];
 source [label="Two tabular datasets and two real HTML documents"];
 raw [label="raw\nOriginal CSV, ZIP, HTML and metadata bytes"];
 curated [label="curated\n5,000-row deterministic sample\n520 cleaned rows and extracted text"];
 meta [label="metadata\nSource URLs, rights, SHA-256\nQuality profiles and parent lineage"];
 registry [label="DataSource / IngestionRun / LakeObject"];
 docs [label="PlanDocument and SurveyDocument\nExplicit knowledge-document roles"];
 obs [label="ExternalObservation\n5,520 rows with separate target schemes"];
 source -> raw; raw -> curated [label="validate and transform"];
 raw -> meta [label="register"]; curated -> meta [label="register"];
 meta -> registry; registry -> docs [label="unstructured linkage"];
 registry -> obs [label="source object and row identity"];
}'''
}
cloud=ROOT/'evidence/cloud_deployment.json'
if cloud.exists() and json.loads(cloud.read_text()).get('status')=='VERIFIED':
 graphs['Reference_Architecture']=graphs['Reference_Architecture'].replace('Azure upload pending verification','Azure objects verified')
for name,dot in graphs.items():
 src=OUT/(name+'.dot');src.write_text(dot)
 subprocess.run(['dot','-Tpdf',str(src),'-o',str(OUT/(name+'.pdf'))],check=True)
 subprocess.run(['dot','-Tpng','-Gdpi=160',str(src),'-o',str(OUT/(name+'.png'))],check=True)
with fitz.open(OUT/'Logical_Model.pdf') as pdf:
 p=pdf[0];scale=5000/max(p.rect.width,p.rect.height);p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).save(OUT/'Logical_Model.png')
print('Logical model, architecture and lake diagrams exported.')
