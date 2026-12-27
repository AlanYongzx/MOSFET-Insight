"""V3.12. Geometric evidence, caption association and robust axis calibration.
Positions are unrotated PDF points. No table-value anchors or device templates.
"""
import math,re
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from engine38 import consensus,pdf,number
from semantic39 import axis,strip_words,meaning,norm

caption=re.compile(r'(?i)^\s*(?:fig(?:ure)?\.?|diagram|图)\s*([0-9]{1,3}(?:[-.]\d{1,2})?[a-c]?)\s*[:.\-–]?\s*(.*)')
def captions(pg):
 result=[]
 for block in pg.get_text('dict',flags=0)['blocks']:
  for line in block.get('lines',[]):
   txt=''.join(s['text'] for s in line['spans']).strip()
   m=caption.match(txt)
   if not m:continue
   l,t,r,b=line['bbox']
   result.append(((l+r)/2,(t+b)/2,m[1],m[2]))
 if not result:
  for l,t,r,b,txt,*_ in pg.get_text('blocks'):
   txt=' '.join(txt.split())
   if re.match(r'(?i)^(typical|maximum|典型|最大|normalized|output characteristics|transfer characteristics|capacitance)',txt):
    result.append(((l+r)/2,b,'',txt[:215]))
 return result

def render(pg,s=2,clip=None):
 p=pg.get_pixmap(matrix=pdf.Matrix(s,s),colorspace=pdf.csGRAY,clip=clip,alpha=False)
 return np.frombuffer(p.samples,np.uint8).reshape(p.height,p.width),p.x,p.y

def strokes(a):
 # Suppress the many thin discontinuities in scan-converted PDF strokes.
 f=ndi.maximum_filter1d(a,4,axis=1)
 f=ndi.minimum_filter1d(f,100,axis=1,mode='constant')
 return ndi.maximum_filter1d(f,97,axis=1)
def centres(v,thr=.70):
 idx=np.flatnonzero(v>thr)
 return [float((g[0]+g[-1])/2) for g in np.split(idx,np.flatnonzero(np.diff(idx)>1)+1) if len(g)]
def rectangles(g):
 # Use connected long runs, masking multi-column section dividers.
 a=g<245;h=strokes(a);v=strokes(a.T).T
 v[:,v.mean(0)>.79]=False;h[h.mean(1)>.84,:]=False
 lab,_=ndi.label(ndi.maximum_filter(h|v,3))
 out=[]
 for sy,sx in ndi.find_objects(lab):
  w=sx.stop-sx.start;ht=sy.stop-sy.start
  if not (140<w<g.shape[1]*.90 and 100<ht<g.shape[0]*.54 and .45<w/ht<4):continue
  xs=centres(v[sy,sx].mean(0));ys=centres(h[sy,sx].mean(1))
  if len(xs)<2 or len(ys)<2:continue
  if xs[-1]-xs[0]<134 or ys[-1]-ys[0]<94:continue
  out.append([(sx.start+.5+xs[0])/2,(sy.start+.5+ys[0])/2,(sx.start+.5+xs[-1])/2,(sy.start+.5+ys[-1])/2])
 return [B for B in out if not any(B[0]<=l and B[1]<=t and B[2]>=r and B[3]>=b and B[2]-B[0]>r-l+3 for l,t,r,b in out)]

def assign(boxes,caps):
 if not caps or not boxes:return {}
 # Infer top/bottom placement jointly so missing panels don't shift a column.
 scores=np.zeros((len(boxes),len(caps)))
 above=sum(any(l-25<x<r+25 and 0<t-y<73 for l,t,r,b in boxes)for x,y,*_ in caps)
 below=sum(any(l-25<x<r+25 and 0<y-b<73 for l,t,r,b in boxes)for x,y,*_ in caps)
 for i,(l,t,r,b) in enumerate(boxes):
  for j,(x,y,*_) in enumerate(caps):
   gap=min(abs(t-y),abs(y-b))
   if l-25<x<r+25 and gap<73 and (y<=t+3 or y>=b-3):
    scores[i,j]=125-gap-.42*abs(x-(l+r)/2)+(70 if (above>below and y<t or below>above and y>b) else 0)
 return {int(i):caps[j][2:]for i,j in zip(*linear_sum_assignment(-scores)) if scores[i,j]>0}

def classify(title,ax,ay,body,rt):
 c=norm(title);x,y,u=meaning(ax,ay,title,body,rt)
 if re.search('operatingarea|reverseconduct|bodydiode|quadrant|gatecharge|threshold|thermalimpedance|powerdissipa',c):return 'other'
 if re.search('switchingenerg|switchingloss|开关能量',c):
  if re.search('voltage|电压',c.split('testcircuit')[0]):return 'energy_v'
  if re.search('draincurrent|loadcurrent|id$|电流',c.split('testcircuit')[0]):return 'energy_i'
 if re.search('storedenergy|eoss|储存能量',c) and not re.search('eas|avalanche',norm(ay)):return 'eoss'
 if 'qoss' in c or 'outputcharge' in c:return 'qoss'
 if re.search('capacitance|电容',c) or y in ('C','Coss'):return 'capacitance'
 if re.search('transfer|转移特性|transconduct',c):return 'transfer' if 'transconduct' not in c else 'other'
 if re.search('outputcharacter|saturationcharacter|输出特性',c):return 'output'
 if re.search('onresistance|onstateresistan|rdson|导通电阻',c):return 'rds'
 if y=='ID' and x in ('VGS','VDS'):return 'output' if x=='VDS' else 'transfer'
 if y in ('Eoss','Qoss','RDS'):return y.lower()
 return 'other'

def grid_labels(pg,B,hor):
 # Read individual labels centered at long rules. Ignore scale names beyond the frame.
 from raster32 import read_tick
 l,t,r,b=B
 g,dx,dy=render(pg,4,[l-28,t-6,r+12,b+14])
 i,j,u,v=map(round,[4*l-dx,4*t-dy,4*r-dx,4*b-dy])
 mask=g[max(j,0):v+1,max(i,0):u+1]<210
 if min(mask.shape)<40:return []
 xs=centres(mask.mean(0 if hor else 1),.59)
 if not 3<=len(xs)<=24:return []
 labels=[]
 for a,x in enumerate(xs):
  gap=min(x-xs[a-1] if a else 120,xs[a+1]-x if a+1<len(xs)else 120)
  half=int(min(40 if hor else 16,.48*gap))
  if half<8:continue
  if hor:
   X=round(i+x);v0=read_tick(g[v+6:v+38,max(0,X-half):X+half])
   if v0!=None:labels.append(((X+dx)/4,b+5,str(v0)))
  else:
   Y=round(j+x);v0=read_tick(g[max(0,Y-half):Y+half,max(0,i-73):max(0,i-5)])
   if v0!=None:labels.append((l-6,(Y+dy)/4,str(v0)))
 return labels

def calibrate(pg,B,ww,fig='',title=''):
 l,t,r,b=B
 def text(a,c,e,f):return ' '.join(s for x,y,s in ww if a<x<e and c<y<f)
 ax=text(l-10,b,r+22,b+30);ay=text(l-45,t-8,l,b+3)
 body=text(l,t,r,b);rt=text(r,t-6,r+40,b)
 k=classify(title,ax,ay,body,rt)
 X,Y,U=meaning(ax,ay,title,body,rt)
 xu,yu={'output':('V','A'),'transfer':('V','A'),'energy_v':('V',U or 'μJ'),'energy_i':('A',U or 'μJ'),'capacitance':('V',U or 'pF'),'rds':({'VGS':'V','ID':'A','TJ':'°C'}.get(X,''),U),'eoss':('V',U or 'μJ'),'qoss':('V',U or 'nC')}.get(k,('',U))
 issues=[];axes=[];logs='';ticks={};via='PDF'
 if k=='capacitance' and (Y in ('RDS','VTH','VGS','ID') or X=='TJ' or re.search('eas|avalanche',norm(ay))):
  issues.append('图题与轴标注冲突，请确认曲线类型');k='other';xu=yu=''
 if k in ('energy_i','energy_v','eoss'):
  match=re.search(r'(?<![A-Za-z])([mnµμu]?J)\b',ay)
  if match:yu=match[1].replace('u','μ').replace('µ','μ')
  elif not U:issues.append('能量单位按 μJ 预填，请核对')
 if k=='capacitance' and not U:issues.append('电容单位按 pF 预填，请核对')
 if k=='qoss' and not U:issues.append('电荷单位按 nC 预填，请核对')
 for key,origin,end in [('x',l,r),('y',b,t)]:
  refs=[];hor=key=='x'
  values,log,n=axis(ww,hor,l,t,r,b,[None,None],False,refs)
  if not n and (k!='other' or (not title and not fig and len(ww)<28)):
   if hor:crop=[l-10,b+.9,r+10,b+12]
   else:crop=[l-26,t-5,l-1,b+5]
   g,dx,dy=render(pg,4,crop)
   extra=[(x+dx/4,y+dy/4,s) for x,y,s in strip_words(g,0,0,g.shape[1],g.shape[0])]
   values,log,n=axis(extra,hor,l,t,r,b,[None,None],False,refs)
   via='PDF / OCR'
  if k=='capacitance' and (not n or (hor and n<=3 and not log)):
   alt=[]
   vv,ll,nn=axis(grid_labels(pg,B,hor),hor,l,t,r,b,[None,None],False,alt)
   if nn>n:
    refs=alt;values,log,n=vv,ll,nn;via='网格 / OCR'
  if n<3:issues.append(key.upper()+' 轴基准不足')
  if log:logs+=key
  ticks[key]=[[round(origin+(end-origin)*f,3),v] for f,v in sorted(refs)]
  axes.extend(values)
 if k=='capacitance' and ((axes[0]!=None and axes[0]<-1) or (axes[3]!=None and yu=='pF' and axes[3]<15)):
  issues.append('量程与电容图不一致，请核对图题和单位');k='other';xu=yu=''
 if not xu or not yu:issues.append('单位待核对')
 conditions=re.findall(r'(?:[TVIR]\s*(?:[JGDAS]+)?|f)\s*=\s*[-+]?\d+(?:\.\d+)?(?:\s*(?:,|to|~)\s*[-+]?\d+(?:\.\d+)?)*\s*(?:°\s*C|℃|[pnumkMμµ]?(?:V|A|Hz|Ω|Ω))',title+' '+body,re.I)
 return dict(p=pg.number+1,fig=fig,title=title,kind=k,box=B,axes=axes,logs=logs,ticks=ticks,source=via,issues=issues,xunit=xu,yunit=yu,condition=' · '.join(dict.fromkeys(conditions))[:180])

def words(pg):
 return [((l+r)/2,(t+b)/2,w.strip('\x03')) for l,t,r,b,w,*_ in pg.get_text('words')]
def recalibrate(pg,box):
 return calibrate(pg,box,words(pg))
def panels(doc):
 out=[]
 for pg in list(doc):
  s=pg.get_text()
  if max(pg.rect)>1500:continue
  if len(s)>80 and not re.search(r'fig(?:ure)?\.?\s*\d|图\s*\d|diagram\s*\d|typical (?:character|capacitance|output|transfer|switching|on.state)|典型',s,re.I):
   if len(s.split())>40 or not any(a[2]>220 and a[3]>130 for a in pg.get_images()):continue
  boxes=rectangles(render(pg)[0])
  if not boxes:continue
  ww=words(pg);names=assign(boxes,captions(pg))
  for i,B in enumerate(boxes[:12]):
   if i not in names and len(ww)>=28 and len(boxes)<2:continue
   f=calibrate(pg,B,ww,*names.get(i,('','')))
   if f['fig'] or f['title'] or None not in f['axes'] or (len(ww)<28 and len(boxes)>1):out.append(f)
 return out
