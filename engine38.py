"""Scale-relative page frames, tick consensus and constrained raster tracing."""
import re,math
from collections import Counter
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from raster32 import grid,render,ticks
from zth37 import decades,clean,pdf
from pathlib import Path
_api=None
def ocr(a,mode=6):
 global _api
 import tesserocr as tr
 if _api is None:_api=tr.PyTessBaseAPI(path=str(Path(__file__).parent/'tessdata'),lang='eng')
 if not a.size:return ''
 _api.SetPageSegMode(mode);_api.SetImage(Image.fromarray(np.ascontiguousarray(a)))
 return _api.GetUTF8Text().strip()

def number(s):
 s=s.strip().replace('−','-').replace('μ','u').replace('µ','u').replace('×10^','e')
 if re.fullmatch(r'10-\d+',s):s='1e'+s[2:]
 if re.fullmatch(r'10\^[+-]?\d+',s):s='1e'+s[3:]
 m=re.fullmatch(r'([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)([pnumkM]?)(?:s|V|A|W|F|J|C|Ω)?',s)
 if m:
  x=float(m[1])*10.**dict(zip('pnum kM',[-12,-9,-6,-3,0,3,6]))[m[2] or ' ']
  if abs(x)<1e16:return x

def consensus(labels):
 # All coordinates run from 0 to 1 in increasing data order.
 best=None
 for log in (False,True):
  a=[(x,math.log10(y) if log else y) for x,y in labels if y!=None and (not log or y>0)]
  if len(a)<3:continue
  x,y=np.array(a[:64]).T
  for i,j in zip(*np.where(x[:,None]-x>.32)):
   k=(y[i]-y[j])/(x[i]-x[j])
   if not k>0:continue
   ok=abs((y-y[i])/k+x[i]-x)<.018
   if len(set(y[ok]))<3 or np.ptp(x[ok])<.52:continue
   score=(len(set(y[ok])),np.ptp(x[ok]))
   if best and best[0]>=score:continue
   slope,b=np.polyfit(x[ok],y[ok],1)
   def snap(v):
    if abs(v-round(v))<.012*slope and (log or slope>1):v=round(v)
    return float('%.5g'%(10.**v if log else v))
   if log and (b<-16 or slope+b>16):continue
   best=score,[snap(b),snap(slope+b)],log
 return best

def panels(g):
 H,W=g.shape
 boxes=list(grid(g,True))
 for box,xs,ys in boxes:
  l,t,r,b=box
  if any(l<a and t<c and r>e and b>f for (a,c,e,f),_,_ in boxes):continue
  a=g[t:b+1,l:r+1]<242
  nx=decades(a,range(3,10));ny=decades(a.T[:,::-1],range(2,7))
  yield dict(box=box,xs=xs,ys=ys,nx=nx,ny=ny,xy=[[l/W,b/H],[r/W,t/H]])
def frames(pg):
 g=render(pg).min(2)
 words=[((l+r)*2,(t+b)*2,number(clean(w))) for l,t,r,b,w,*_ in pg.get_text('words')]
 out=[]
 for p in panels(g):
  l,t,r,b=p['box']
  def fit(x,y):
   return consensus([((i-l)/(r-l),v) for i,v in x]),consensus([((b-j)/(b-t),v) for j,v in y])
  x,y=fit([(i,v) for i,j,v in words if l-32<i<r+32 and b<j<b+64],[(j,v) for i,j,v in words if l-115<i<l and t-25<j<b+25])
  via='文字'
  if (not x or not y) and len(out)<8 and l>80:
   a,c=fit(*ticks(g,p['box'],p['xs'][:28],p['ys'][:28]))
   x=x or a;y=y or c;via='文字 / OCR'
  out.append(dict(xy=p['xy'],axes=(x[1] if x else [None,None])+(y[1] if y else [None,None]),logs=('x' if x and x[2] else '')+('y' if y and y[2] else ''),via=via))
 return out

def tracks(rgb,goal=None):
 # Dynamic programming over a normalised lattice. Preserve shared tails
 # by penalising only the non-converged portions after each path.
 h,w=rgb.shape[:2];H,W=300,240
 g=rgb.min(2);ink=g<175
 flat=(ink.mean(0)>.44)[None,:]|(ink.mean(1)>.45)[:,None]
 ink[flat & (np.ptp(rgb,axis=2)<30)]=0
 ink[:3]=0;ink[-3:]=0
 score=ndi.maximum_filter(ink,(max(2,h//H+1),max(3,w//W+1)))
 a=ndi.zoom(score.astype(float),(H/h,W/w),order=1)
 a=ndi.gaussian_filter(a,(.85,.5));a=np.minimum(1,a*1.55)
 y=np.arange(H)
 for branch in range(1 if goal!=None else 6):
  cost=(y*.045 if goal!=None else np.zeros(H));back=[];delta=np.arange(-1,6)
  idx=y[:,None]+delta
  penalty=np.where(delta<0,1.3,.048*abs(delta-1))
  for col in range(W):
   opts=np.pad(cost,(1,5),constant_values=-1e6)[idx+1]-penalty
   choice=opts.argmax(1);back.append(delta[choice])
   cost=opts[y,choice]+a[:,col]+.08*y/H
   if goal!=None:
    below=np.cumsum((a[::-1,col]>.38))[::-1]
    cost-=.27*np.minimum(1,below/6)*(col<.56*W)
    cost-=.26*np.maximum(0,(y/H-goal)-.05)*(col>.72*W)
  k=int(np.argmax(cost if goal==None else cost-.9*abs(y-goal*H)))
  path=[]
  for step in back[::-1]:path.append(k);k+=step[k]
  u=np.array(path[::-1]);x=np.arange(W)
  good=a[u,x]>.34
  if good.sum()<.46*W:break
  q=x[good];v=u[good]
  if q[0]>.23*W or q[-1]<.81*W or np.diff(q).max()>.19*W:break
  yield q/(W-1),ndi.median_filter(v,3)/(H-1),round(float(good.mean()),3)
  a[(abs(y[:,None]-u)<6)&(x<W*.78)]=0


