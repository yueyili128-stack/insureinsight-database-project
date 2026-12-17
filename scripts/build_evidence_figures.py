from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json
D=Path(__file__).resolve().parents[1]/'docs'
lines=(D/'Database_Write_Output.txt').read_text().splitlines()
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',22)
w=max(int(font.getlength(x)) for x in lines)+70;h=len(lines)*33+50
im=Image.new('RGB',(w,h),'white');draw=ImageDraw.Draw(im)
for i,l in enumerate(lines):draw.text((35,25+i*33),l,font=font,fill='black')
im.save(D/'diagrams/database_write_evidence.png')
b=json.loads((D/'orm_benchmark.json').read_text());fig,axs=plt.subplots(1,2,figsize=(9,2.3),layout='constrained')
for ax,key,title in [(axs[0],'count','SELECT statements'),(axs[1],'ms','Median elapsed time (ms)')]:
 vals=[b[x]['select_count'][0] if key=='count' else b[x]['median_ms'] for x in ['per_row_orm','joined_orm']]
 ax.barh(['Per-row ORM','Joined projection'],vals,color=['#777777','#222222'],height=.5)
 ax.set_title(title,fontsize=11);ax.set_xlim(0,max(vals)*1.32);ax.invert_yaxis();ax.spines[['top','right']].set_visible(False);ax.tick_params(labelsize=9)
 for i,v in enumerate(vals):ax.text(v+max(vals)*.03,i,f'{v:.2f}' if key=='ms' else str(v),va='center',fontsize=10)
fig.savefig(D/'diagrams/query_optimization.png',dpi=220);plt.close(fig)
