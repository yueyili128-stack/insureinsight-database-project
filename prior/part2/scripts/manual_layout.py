import math,heapq,itertools

def make_layout(M,R,NODE):
 order=[['Account','Associate'],['Contract','Customer'],['Integration']]
 rowdata=[]
 for group_row in order:
  panels=[]
  for group in group_row:
   names=[n for n,e in M.items() if e['group']==group]
   # Put core entities early; balance three columns by accumulated height.
   heights=[0,0,0];local={}
   for n in names:
    col=min(range(3),key=lambda k:heights[k]);h=math.ceil(NODE[n]['h']/10)*10;NODE[n]['h']=h
    local[n]=(col,heights[col]);heights[col]+=h+70
   panels.append((group,local,max(heights)+70))
  rowdata.append((panels,max(v[2] for v in panels)))
 TOP=185;pad=50;GW=1960;allnodes={};panellist=[];top=0
 for panels,rowheight in rowdata:
  for gi,(group,local,ph) in enumerate(panels):
   px=gi*990
   panellist.append(dict(group=group,x=px+60,y=top+TOP,w=960,h=rowheight-25))
   for n,(col,y) in local.items():
    # Values here are top-down relative to graph area; exporter adds TOP and pad.
    allnodes[n]=(px+40+col*300,top+60+y)
  top+=rowheight+40
 GH=top-25
 objects=[]
 for n,(x,y) in allnodes.items():
  v=NODE[n];cx=x+v['w']/2;cy=GH-y-v['h']/2;objects.append(dict(name=n,pos=f'{cx},{cy}'))
 # Route across a 10-point grid. Nodes are obstacles; relationship lines never pass through entity text.
 step=10;nx=int((GW+2*pad)/step)+5;ny=int((GH+TOP+pad)/step)+5
 blocked=set();boxes={}
 for n,(x,y) in allnodes.items():
  v=NODE[n];xx=x+pad;yy=y+TOP;boxes[n]=(xx,yy,v['w'],v['h'])
  for a in range(math.ceil((xx-6)/step),math.floor((xx+v['w']+6)/step)+1):
   for b in range(math.ceil((yy-6)/step),math.floor((yy+v['h']+6)/step)+1):blocked.add((a,b))
 # Keep domain labels free of connector lines.
 for p in panellist:
  for a in range(int(p['x']/step),int((p['x']+p['w'])/step)+1):
   for b in range(int(p['y']/step),int((p['y']+30)/step)+1):blocked.add((a,b))
 def anchors(n,fields,other,source=False):
  x,y,w,h=boxes[n];ox,oy,ow,oh=boxes[other]
  ixs=[j for j,f in enumerate(M[n]['fields']) if f['name'] in fields]
  ey=y+28+16*(sum(ixs)/len(ixs)+.5)
  side=1 if ox+ow/2>=x+w/2 else -1
  if n==other:side=1
  ex=x+w if side==1 else x
  stub=(ex+side*25,ey);grid=(round(stub[0]/step),round(stub[1]/step))
  # Align stub to the same outside grid column without entering a node.
  stub=(grid[0]*step,ey)
  return (ex,ey),stub,grid
 usage={};counter=itertools.count();edges=[]
 def route(start,end):
  if start==end:return [start]
  heap=[];best={};prev={};goal=None
  for direction in [0,1]:
   st=(start[0],start[1],direction);best[st]=0;heapq.heappush(heap,(abs(start[0]-end[0])+abs(start[1]-end[1]),next(counter),st))
  while heap:
   _,_,cur=heapq.heappop(heap);x,y,di=cur;g=best[cur]
   if (x,y)==end:goal=cur;break
   for dx,dy,nd in [(1,0,0),(-1,0,0),(0,1,1),(0,-1,1)]:
    p=(x+dx,y+dy)
    if p!=end and p in blocked:continue
    if not(0<=p[0]<nx and 18<=p[1]<ny):continue
    st=(p[0],p[1],nd);ng=g+1+(2.5 if nd!=di else 0)+min(8,usage.get(p,0))*.8
    if ng<best.get(st,1e50):
     best[st]=ng;prev[st]=cur;heu=abs(p[0]-end[0])+abs(p[1]-end[1]);heapq.heappush(heap,(ng+heu,next(counter),st))
  assert goal is not None,(start,end)
  path=[];cur=goal
  while cur in prev:path.append((cur[0],cur[1]));cur=prev[cur]
  path.append((cur[0],cur[1]));path.reverse()
  for p in path:usage[p]=usage.get(p,0)+1
  # Compress collinear points to native waypoints.
  clean=[path[0]]
  for j in range(1,len(path)-1):
   if (path[j][0]-path[j-1][0],path[j][1]-path[j-1][1]) != (path[j+1][0]-path[j][0],path[j+1][1]-path[j][1]):clean.append(path[j])
  clean.append(path[-1]);return clean
 for idx,r in enumerate(R):
  a,astub,ag=anchors(r['parent'],r['target'],r['child'],True);b,bstub,bg=anchors(r['child'],r['columns'],r['parent'])
  gridpath=route(ag,bg);pts=[a,astub]+[(x*step,y*step) for x,y in gridpath]+[bstub,b]
  pts=[p for j,p in enumerate(pts) if j==0 or p!=pts[j-1]]
  # Export back to GraphViz convention consumed by the renderer.
  arr=[(x-pad,GH-(y-TOP)) for x,y in pts]
  edges.append(dict(id='r'+str(idx),pos='',_draw_=[dict(op='B',points=arr)]))
 return dict(bb=f'0,0,{GW},{GH}',objects=objects,edges=edges,panels=panellist)
