"""SOA candidates. Coordinates in PDF points until the final log-axis conversion."""
import math,re
import numpy as np
from engine38 import panels,render,number,ocr
from scipy import ndimage as ndi

def captions(doc):
 for pg in doc:
  text=pg.get_text().replace('\x03',' ')
  if not re.search(r'safe\s*operat|安全工作区|安全操作区|安全运行区|\bSOA\b',text,re.I):continue
  for block in pg.get_text('dict',flags=64)['blocks']:
   for line in block.get('lines',[]):
    s=' '.join(v['text'].replace('�',' ') for v in line['spans']).replace('\x03',' ').replace('\xa0',' ').strip()
    if not re.search(r'safe\s*operat|安全工作区|安全操作区|安全运行区|\bSOA\b',s,re.I):continue
    if re.search(r'limited by|updated|changed|revision|\.{3}|width limit|refer to|see fig|according|pulse width',s,re.I):continue
    if len(s)>100:continue
    l,t,r,b=line['bbox']
    yield pg.number+1,(l+r)/2,(t+b)/2,s

def calibrate(words,l,t,r,b):
 out=[];counts=[]
 for hor in (True,False):
  ticks=[]
  for x,y,s in words:
   if not (l-10<x<r+10 and b<y<b+14 if hor else l-33<x<l and t-6<y<b+6):continue
   s=s.replace('−','-').replace('–','-').replace(',','')
   v=number(s)
   if v and v>0:ticks.append((x if hor else -y,s,math.log10(v)))
  powers=[(x,float(s[2:])) for x,s,v in ticks if re.fullmatch('10-?[0-9]',s)]
  a=powers if len(powers)>=3 and any(y not in (0,1) for x,y in powers) else [(x,y) for x,s,y in ticks]
  span=r-l if hor else b-t
  best=None
  for x,v in a:
   for u,w in a:
    if u-x<.32*span or w<=v:continue
    k=(u-x)/(w-v)
    if not .115*span<k<.8*span:continue
    group=[(i,j) for i,j in a if abs(i-x-(j-v)*k)<3.3]
    if len(set(j for i,j in group))<3:continue
    X,Y=np.array(group).T
    if np.ptp(X)<.31*span:continue
    slope,offset=np.polyfit(Y,X,1)
    rms=float(np.mean((X-offset-slope*Y)**2)**.5)
    score=(len(set(Y)),round(float(np.ptp(X)),1),-rms)
    if rms<1.8 and (not best or score>best[0]):best=score,float(slope),float(offset)
  if not best:return None,[]
  counts.append(best[0][0]);out.extend(best[1:])
 return out,counts

def labels(words,l,t,r,b):
 pool=[(x,y,s) for x,y,s in words if l-1<x<r+32 and t-5<y<b+3]
 ts=set()
 for x,y,s in pool:
  if s.upper()=='DC':ts.add(0)
  if re.fullmatch(r'[\d.]+',s):
   units=[w for a,c,w in pool if x<a<x+22 and abs(c-y)<3.5 and re.fullmatch('[nµμum]s',w)]
   if units:s+=units[0]
  m=re.fullmatch(r'(\d+(?:\.\d+)?)([nµμum]?)s',s)
  if m:ts.add(float(m[1])*dict(zip('nµμum',[.001,1,1,1,1000])).get(m[2],1e6))
 return sorted(ts,key=lambda v:v or 1e15)

def vectors(paths,l,t,r,b):
 curves=[];seg=[];strokes=[]
 for q in paths:
  rect=q['rect']
  if rect.x1<l or rect.x0>r or rect.y0>b or rect.y1<t:continue
  if q.get('color') and min(q['color'])>.83 and not (len(q['items'])==1 and q['items'][0][0]=='l' and rect.width<3 and rect.height<4):continue
  pts=[]
  for item in q['items']:
   if item[0] not in ('l','c'):continue
   (x,y),(u,v)=item[1],item[-1]
   if x>u:x,y,u,v=u,v,x,y
   if x<l-4 or u>r+4 or y<t-4 or v>b+4 or min(y,v)<t-4 or max(y,v)>b+4 or u-x<.02:continue
   if abs(v-y)>max(4,6*(u-x)):continue
   pts.extend([(x,y),(u,v)])
  if not pts:continue
  pts=sorted(set(pts))
  if len(pts)==2 and pts[1][0]>pts[0][0]+.3 and pts[1][1]>pts[0][1]+.1 and (q.get('width') or 0)>.35:
   strokes.append(pts)
  if len(pts)==2 and .35<pts[1][0]-pts[0][0]<6 and pts[1][1]>pts[0][1]+.1:
   col=q.get('color')
   if col and max(col)-min(col)>.13:seg.append((tuple(col),pts))
  if len(pts)<2 or pts[-1][0]-pts[0][0]<.095*(r-l):continue
  if max(abs(j[0]-i[0])<.01 and abs(j[1]-i[1])>2 for i,j in zip(pts,pts[1:])):continue
  yy=[q[1] for q in pts];a=yy.index(min(yy))
  if (yy[-1]-min(yy)<.04*(b-t) and (len(pts)<8 or max(yy)-min(yy)<.1*(b-t))) or pts[-1][0]<l+.49*(r-l):continue
  if any(v[1]<u[1]-1 for u,v in zip(pts[a:],pts[a+1:])):continue
  if any(v[1]>u[1]+1 for u,v in zip(pts[:a],pts[1:a+1])):continue
  if any(v[0]-u[0]<.005 for u,v in zip(pts,pts[1:])):continue
  curves.append(pts)
 # Join only touching monotone vector segments. Leave gaps and crossings unfilled.
 if len(strokes)>=3:
  chains=[]
  for start,end in sorted(strokes):
   matches=[v for v in chains if math.dist(v[-1],start)<.23 and v[-1][0]<end[0]]
   if len(matches)==1:matches[0].append(end)
   else:chains.append([start,end])
  for chain in chains:
   x,y=chain[0];u,v=chain[-1]
   if len(chain)<3 or u-x<.09*(r-l) or v-y<.04*(b-t) or u<l+.49*(r-l):continue
   curves=[z for z in curves if len(z)>2 or not (z[0] in chain and z[-1] in chain)]
   curves.append(chain)
 if not curves:
  for col in set(c for c,_ in seg):
   pts=sorted(p for c,pp in seg if c==col for p in pp)
   if len(pts)<6 or pts[-1][0]-pts[0][0]<.09*(r-l):continue
   x,y=np.array(pts).T;k,a=np.polyfit(x,y,1)
   if .08<k<4 and np.max(np.abs(y-k*x-a))<1.6 and max(np.diff(x))<12:curves.append([pts[0],pts[-1]])
 return curves

def raster(g,l,t,r,b):
 # Detect straight declining sections only. Require direct ink support in each bin.
 a=g[round(t*4):round(b*4),round(l*4):round(r*4)]
 h,w=a.shape
 mask=a<140
 mask[:,mask.mean(0)>.49]=False;mask[mask.mean(1)>.48,:]=False
 small=ndi.maximum_filter(mask,(3,3))[::3,::3]
 y,x=np.where(small);H,W=small.shape
 m=x>.28*W;x=x[m];y=y[m]
 if len(x)>W*H*.25 or not len(x):return []
 scores=[]
 for slope in np.arange(.28,2.52,.025):
  c=np.rint(y-slope*x).astype(int)+3*W
  hist=np.bincount(c,minlength=H+3*W+2)
  hist=ndi.uniform_filter1d(hist.astype(float),3)
  for off in np.where((hist==ndi.maximum_filter1d(hist,11))&(hist>.125*W))[0]:
   xx=np.arange(W);yy=np.rint(slope*xx+off-3*W).astype(int)
   ok=(yy>=2)&(yy<H-2)&(xx>3)&(xx<W-3)
   support=np.zeros(W,bool)
   for d in (-1,0,1):support[ok]|=small[yy[ok]+d,xx[ok]]
   xs=np.where(support)[0]
   for group in np.split(xs,np.where(np.diff(xs)>5)[0]+1):
    if len(group)<.18*W or group[-1]<.59*W or len(group)<.72*np.ptp(group):continue
    i,j=group[0],group[-1]
    scores.append((len(group),slope,off-3*W,i,j))
 keep=[]
 for _,s,c,i,j in sorted(scores,reverse=True):
  if any(min(j,f)>max(i,e) and abs((s-k)*(min(j,f)+max(i,e))/2+c-v)<.043*H for k,v,e,f in keep):continue
  keep.append((s,c,i,j))
  if len(keep)>=8:break
 return [[(l+.75*x,t+.75*(s*x+c)) for x in (i,j)] for s,c,i,j in keep]

def extract(doc):
 hits=list(captions(doc));out=[]
 for p in sorted(set(q[0] for q in hits)):
  pg=doc[p-1];g=render(pg).min(2)
  boxes={tuple(float(x)/4 for x in q['box']):q for q in panels(g)}
  words=[((x+u)/2,(y+v)/2,w.replace('\x03','').strip()) for x,y,u,v,w,*_ in pg.get_text('words')]
  paths=pg.get_drawings()
  used=set()
  for _,cx,cy,title in [q for q in hits if q[0]==p]:
   candidates=[]
   for l,t,r,b in boxes:
    if not l-38<cx<r+38:continue
    dist=min(abs(cy-t),abs(cy-b))
    if dist>94 or r-l>pg.rect.width*.64:continue
    below=title.lower().startswith(('diagram','图表')) or (title.lower().startswith('figure') and 'maximum' not in title.lower() and (cy<t or len(title)<45)) or title.lower().startswith('safe')
    if below and cy>t:dist+=80
    if not below and cy<b:dist+=80
    if len(labels(words,l,t,r,b))>=2:dist-=110
    candidates.append((dist+.14*abs(cx-(l+r)/2),(l,t,r,b)))
   if not candidates:continue
   box=min(candidates)[1]
   if box in used:continue
   used.add(box);l,t,r,b=box
   cal,counts=calibrate(words,*box)
   opt=boxes[box]
   if not cal and opt['ny'] and opt['nx']:
    from raster32 import ticks
    xt,yt=ticks(g,opt['box'],opt['xs'],opt['ys'])
    readings=[(x/4,b+5,str(v)) for x,v in xt]+[(l-6,y/4,str(v)) for y,v in yt]
    cal,counts=calibrate(readings,*box)
   if cal:
    for j,(base,span,dec) in enumerate([(l,r-l,opt['nx']),(-b,b-t,opt['ny'])]):
     slope,offset=cal[j*2:j*2+2]
     start=(base-offset)/slope
     if dec and abs(span/slope-dec)<.095 and abs(start-round(start))<.085:
      cal[j*2:j*2+2]=[span/dec,base-round(start)*span/dec]
   times=labels(words,*box)
   raw=vectors(paths,*box);via='PDF 矢量'
   if not raw:
    clean=g.copy()
    for x,y,u,v,s,*_ in pg.get_text('words'):
     if l<x<r and t<y<b:
      clean[int(y*4):int(v*4)+1,int(x*4):int(u*4)+1]=255
    raw=raster(clean,*box);via='栅格直线段'
   raw.sort(key=lambda q:q[-1][1])
   context=' '.join(s for x,y,s in words if l-15<x<r+27 and t-6<y<b+30)
   compact=context.replace(' ','').upper()
   boundary='JA' if re.search('R(?:Θ|TH)JA|ZTHJA',compact) else 'JC' if re.search('R(?:Θ|TH)JC|TC=|ZTHJC',compact) else '?'
   frame=dict(context=context[:500],boundary=boundary,page=p,title=title,box=box,size=[pg.rect.width,pg.rect.height],ticks=counts,times=times,method=via,branches=[],issues=[])
   out.append(frame)
   if not cal:frame['issues'].append('双对数刻度不足');continue
   k,a,h,c=cal
   X=lambda x:10**((x-a)/k)
   Y=lambda y:10**((-y-c)/h)
   frame['axes']=[X(l),X(r),Y(b),Y(t)]
   if not (.00001<X(l)<X(r)<1e6 and 1e-8<Y(b)<Y(t)<1e7):frame['issues'].append('轴范围异常');continue
   if not raw:frame['issues'].append('未找到连续下降边界');continue
   if via=='栅格直线段':
    frame['issues'].append('栅格片段需逐条核对时长')
   if not times or len(times)!=len(raw):frame['issues'].append('时长数和轨迹数不一致')
   for j,pts in enumerate(raw):
    data=[]
    for (x,y),(u,v) in zip(pts,pts[1:]):
     for f in np.arange(0,1,1/math.ceil((u-x)/3)):data.append([X(x+f*(u-x)),Y(y+f*(v-y))])
    data.append([X(pts[-1][0]),Y(pts[-1][1])])
    frame['branches'].append(dict(us=times[j] if len(times)==len(raw) and via!='栅格直线段' else None,points=data))
   for A,B in zip(frame['branches'],frame['branches'][1:]):
    x,y=np.log(A['points']).T;u,v=np.log(B['points']).T
    if max(x[0],u[0])>=min(x[-1],u[-1]):continue
    q=np.linspace(max(x[0],u[0]),min(x[-1],u[-1]),40)
    if max(np.interp(q,u,v)-np.interp(q,x,y))>.09:
     frame['issues'].append('曲线顺序异常')
     for z in frame['branches']:z['us']=None
     break
 return out
