from pathlib import Path
import json,csv,subprocess,html,math
from settings import ROOT, OUT, WORK
model=json.loads((ROOT.parent/'model/logical_model.json').read_text());M=model['entities'];R=model['relationships'];rows=[f for e in M.values() for f in e['fields']]
# Native shapes sized from the complete attribute list; fields are separate editable cells.
from reportlab.pdfbase.pdfmetrics import stringWidth
NODE={}
for n,e in M.items():
 lines=[]
 fk={c for r in R if r['child']==n for c in r['columns']}
 for f in e['fields']:
  label=('PK ' if f['name'] in e['primary_key'] else '')+('FK ' if f['name'] in fk else '')+f['name']+' : '+{'integer':'bigint','text':'text','date':'date','timestamp':'timestamptz','decimal':'numeric','boolean':'boolean','json':'jsonb'}[f['type']]+(' ?' if f['nullable'] else '')
  lines.append(label)
 w=max(230,max(stringWidth(l,'Helvetica',10) for l in lines)+20,stringWidth(n,'Helvetica-Bold',12)+20)
 NODE[n]=dict(w=math.ceil(w),h=28+16*len(lines),lines=lines)
colors={'Account':'#d8f2f0','Associate':'#fff0bd','Contract':'#fbe3ca','Customer':'#f8dfeb','Integration':'#e6e9ee'}
colors={g:c for g,c in colors.items() if g in {e['group'] for e in M.values()}}
# One coherent layout. Domain colors identify subject areas without multiple pages or duplicate entities.
dot=['digraph G {','graph [rankdir=LR, splines=polyline, nodesep=0.6, ranksep=1.7, pad=0.3, outputorder=edgesfirst, fontname="Helvetica", bgcolor="white"];','node [shape=box, label="", fixedsize=true];','edge [arrowsize=.4, color="#8292a6"];']
for n,v in NODE.items():dot.append(f'"{n}" [width={v["w"]/72},height={v["h"]/72}];')
for i,r in enumerate(R):
 # Edge ids let the draw.io/PDF render share exactly the same routed geometry.
 dot.append(f'"{r["parent"]}" -> "{r["child"]}" [id="r{i}"];')
dot.append('}');(WORK/'all.dot').write_text('\n'.join(dot))
from manual_layout import make_layout
layout=make_layout(M,R,NODE);(WORK/'layout.json').write_text(json.dumps(layout));print('Graph bounds',layout['bb']);print('Entities',len(M),'Fields',len(rows),'Relationships',len(R))
# Use matching coordinates for the native mxGraph diagram and vector PDF.
from lxml import etree as X
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
bb=list(map(float,layout['bb'].split(',')));GW,GH=bb[2],bb[3];pad=50;TOP=185;W=GW+2*pad;H=GH+TOP+pad
# Diagram follows the graph dimensions; PDF page sizing stays within the standard 14400-point limit.
S=min(1,14000/max(W,H));print('Canvas',W,H,'PDF scale',S)
# GraphViz coordinates are bottom-up. Draw.io is top-down.
objects={o['name']:o for o in layout['objects'] if o['name'] in M}
for n,o in objects.items():
 cx,cy=map(float,o['pos'].split(','));v=NODE[n];v.update(x=cx-v['w']/2+pad,y=GH-cy-v['h']/2+TOP)
mx=X.Element('mxfile',host='app.diagrams.net',version='26.0.0',type='device');dia=X.SubElement(mx,'diagram',id='insurance-erd',name='Four Case Modules');gm=X.SubElement(dia,'mxGraphModel',dx=str(int(W)),dy=str(int(H)),grid='1',gridSize='10',guides='1',tooltips='1',connect='1',arrows='1',fold='1',page='0',pageScale='1',pageWidth=str(int(W)),pageHeight=str(int(H)),math='0',shadow='0');rt=X.SubElement(gm,'root');X.SubElement(rt,'mxCell',id='0');X.SubElement(rt,'mxCell',id='1',parent='0')
c=canvas.Canvas(str(OUT/'Logical_Model.pdf'),pagesize=(W*S,H*S));c.scale(S,S);c.setTitle('Insurance Enterprise Four Case Modules');c.setAuthor('')
def textcell(cid,value,x,y,w,h,font=12,bold=False,fill='none'):
 ce=X.SubElement(rt,'mxCell',id=cid,value=value,vertex='1',parent='1',style=f'text;html=0;align=left;verticalAlign=middle;whiteSpace=wrap;rounded=0;fontFamily=Helvetica;fontSize={font};fontStyle={1 if bold else 0};fillColor={fill};strokeColor=none;');X.SubElement(ce,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
 c.setFillColor(HexColor('#111111'));c.setFont('Helvetica-Bold' if bold else 'Helvetica',font);c.drawString(x,H-y-h/2-font*.34,value)
textcell('title','InsureInsight Part II Logical Model',pad,25,W-2*pad,35,26,True)
textcell('subtitle','One complete logical ER diagram  |  Account PK = (company_code, account_id)  |  40 tables',pad,65,W-2*pad,22,14)
textcell('notation','PK primary key   FK foreign key   ? nullable attribute   |   Parent: 1 or 0..1   Child: 0..*',pad,92,W-2*pad,20,12)
x=pad
for g,color in colors.items():
 wid=stringWidth(g,'Helvetica-Bold',12)+28
 ce=X.SubElement(rt,'mxCell',id='legend_'+g,value=g,vertex='1',parent='1',style=f'rounded=0;whiteSpace=wrap;html=0;fontFamily=Helvetica;fontSize=12;fontStyle=1;fillColor={color};strokeColor=#9aa4ae;');X.SubElement(ce,'mxGeometry',x=str(x),y='128',width=str(wid),height='24',**{'as':'geometry'})
 c.setFillColor(HexColor(color));c.setStrokeColor(HexColor('#9aa4ae'));c.rect(x,H-152,wid,24,fill=1);c.setFillColor(HexColor('#111111'));c.setFont('Helvetica-Bold',12);c.drawString(x+12,H-145,g);x+=wid+12
# Panels are on the same canvas and contain no duplicate entity tables.
for panel in layout.get('panels',[]):
 x,y,w,h=panel['x'],panel['y'],panel['w'],panel['h'];group=panel['group'];color=colors[group]
 ce=X.SubElement(rt,'mxCell',id='panel_'+group,value='',vertex='1',parent='1',style='rounded=0;fillColor=none;strokeColor=#c7cfd7;dashed=1;');X.SubElement(ce,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
 c.setStrokeColor(HexColor('#c7cfd7'));c.setLineWidth(.6);c.setDash([4,4]);c.rect(x,H-y-h,w,h);c.setDash([])
 textcell('panel_title_'+group,group,x+12,y+3,w-24,25,17,True)

# Edges first in both renderers. XML vertices may follow the connecting cells.
def edge_points(e):
 # _draw_ B objects store the Bezier path. mxGraph stores the same points as an explicit polyline.
 arr=next((d['points'] for d in e.get('_draw_',[]) if d['op'] in ['b','B']),None)
 if arr is None:
  arr=[]
  for t in e['pos'].split():
   if t.startswith(('e,','s,')):continue
   x,y=map(float,t.split(','));arr.append([x,y])
 return [(x+pad,GH-y+TOP) for x,y in arr]
def marker(x,y,other,kind):
 # draw relational marks pointing into the relationship, clear of entity text
 dx,dy=other[0]-x,other[1]-y;ln=math.hypot(dx,dy) or 1;ux,uy=dx/ln,dy/ln;px,py=-uy,ux
 def line(a,b):c.line(a[0],H-a[1],b[0],H-b[1])
 if kind=='many':
  for q in [-5,0,5]:line((x,y),(x+10*ux+q*px,y+10*uy+q*py))
  c.circle(x+16*ux,H-(y+16*uy),3.4,stroke=1,fill=0)
 elif kind=='optional':
  line((x+7*ux-5*px,y+7*uy-5*py),(x+7*ux+5*px,y+7*uy+5*py));c.circle(x+16*ux,H-(y+16*uy),3.4,stroke=1,fill=0)
 else:line((x+8*ux-5*px,y+8*uy-5*py),(x+8*ux+5*px,y+8*uy+5*py));line((x+12*ux-5*px,y+12*uy-5*py),(x+12*ux+5*px,y+12*uy+5*py))
for edge in layout['edges']:
 idx=int(edge['id'][1:]);r=R[idx];pts=edge_points(edge)
 # Match the actual node boundary terminal (GraphViz omits the arrow-tip endpoint from its path).
 pos=edge['pos'].split();end=next((t for t in pos if t.startswith('e,')),None)
 if end:
  _,ex,ey=end.split(',');pts.append((float(ex)+pad,GH-float(ey)+TOP))
 style='endArrow=ERzeroToMany;'
 style+='startArrow=ERzeroToOne;' if r['optional'] else 'startArrow=ERone;'
 style+='edgeStyle=none;rounded=0;html=0;endFill=0;startFill=0;strokeColor=#8795a5;strokeWidth=1;'+('dashed=0;' if r['identifying'] else 'dashed=1;dashPattern=6 3;')
 a=NODE[r['parent']];b=NODE[r['child']]
 sx,sy=pts[0];tx,ty=pts[-1]
 style+=f'exitX={(sx-a["x"])/a["w"]};exitY={(sy-a["y"])/a["h"]};exitPerimeter=0;entryX={(tx-b["x"])/b["w"]};entryY={(ty-b["y"])/b["h"]};entryPerimeter=0;'
 ce=X.SubElement(rt,'mxCell',id='rel_'+str(idx),value='',edge='1',parent='1',source=r['parent'],target=r['child'],style=style)
 ce.set('tooltip',f'{r["child"]}({", ".join(r["columns"])}) references {r["parent"]}({", ".join(r["target"])})')
 geo=X.SubElement(ce,'mxGeometry',relative='1',**{'as':'geometry'});arr=X.SubElement(geo,'Array',**{'as':'points'})
 for x,y in pts[1:-1]:X.SubElement(arr,'mxPoint',x=str(round(x,3)),y=str(round(y,3)))
 c.setStrokeColor(HexColor('#8795a5'));c.setLineWidth(.8);c.setDash([] if r['identifying'] else [6,3])
 path=c.beginPath();path.moveTo(pts[0][0],H-pts[0][1])
 for x,y in pts[1:]:path.lineTo(x,H-y)
 c.drawPath(path);c.setDash([])
 marker(*pts[0],pts[1],kind='optional' if r['optional'] else 'one');marker(*pts[-1],pts[-2],kind='many')
# Native entity tables with separately editable attribute rows.
for n,e in M.items():
 v=NODE[n];x,y,w,h=v['x'],v['y'],v['w'],v['h'];color=colors[e['group']]
 ce=X.SubElement(rt,'mxCell',id=n,value=n,vertex='1',parent='1',style=f'swimlane;horizontal=1;startSize=28;collapsible=0;html=0;fontFamily=Helvetica;fontSize=12;fontStyle=1;align=center;rounded=0;fillColor={color};swimlaneFillColor=#ffffff;strokeColor=#364152;strokeWidth=1;');X.SubElement(ce,'mxGeometry',x=str(x),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
 c.setDash([]);c.setFillColor(HexColor('#ffffff'));c.setStrokeColor(HexColor('#364152'));c.setLineWidth(.9);c.rect(x,H-y-h,w,h,fill=1);c.setFillColor(HexColor(color));c.rect(x,H-y-28,w,28,fill=1);c.setFillColor(HexColor('#111111'));c.setFont('Helvetica-Bold',12);c.drawCentredString(x+w/2,H-y-18,n)
 for j,line in enumerate(v['lines']):
  f=e['fields'][j];key=f['name'] in e['primary_key'];row=X.SubElement(rt,'mxCell',id=n+'_field_'+str(j),value=line,vertex='1',parent=n,style=f'text;html=0;align=left;verticalAlign=middle;spacingLeft=9;fontFamily=Helvetica;fontSize=10;fontStyle={1 if key else 0};strokeColor=none;fillColor=none;whiteSpace=wrap;resizable=0;');X.SubElement(row,'mxGeometry',x='0',y=str(28+j*16),width=str(w),height='16',**{'as':'geometry'})
  c.setFont('Helvetica-Bold' if key else 'Helvetica',10);c.drawString(x+9,H-y-28-j*16-11,line)
c.showPage();c.save();(OUT/'Logical_Model.drawio').write_bytes(X.tostring(mx,xml_declaration=True,encoding='UTF-8',pretty_print=True))
# Keep layout and model for verification and report; deliver only the native file, PDF and documentation.
(WORK/'nodes.json').write_text(json.dumps(NODE))
# Basic import invariants: single canvas, every entity once, every FK edge resolvable.
parsed=X.parse(str(OUT/'Logical_Model.drawio'));assert len(parsed.xpath('/mxfile/diagram'))==1
assert len(parsed.xpath('//mxCell[@edge="1"]'))==len(R)
ids=[x.get('id') for x in parsed.xpath('//mxCell')];assert len(ids)==len(set(ids))
for n in M:assert len(parsed.xpath('//mxCell[@id="'+n+'"]'))==1
print('Native XML checks passed:',len(M),'entity tables,',len(rows),'editable attribute rows,',len(R),'relationship edges; one canvas')
