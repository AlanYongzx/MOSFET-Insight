"""Frame-guided extraction of single pulse envelopes from compound PDF paths."""
import re
import numpy as np
from zth36 import scan36,pack,pdf,clean,clusters

def package_reference(doc,name):
 # ST order-code family is used only when a corresponding column is present.
 pkg={'STP':'TO-220','STW':'TO-247','STF':'TO-220FP','STB':'D2PAK','STD':'DPAK'}.get(name[:3])
 for pg in list(doc)[:5]:
  words=[((l+r)/2,(t+b)/2,clean(w).upper().replace('²','2')) for l,t,r,b,w,*_ in pg.get_text('words')]
  for x,y,w in words:
   if not re.fullmatch('JUNCTION-(TO-)?CASE',w):continue
   row=sorted((u,v) for u,k,v in words if abs(y-k)<5 and u>x)
   if not any('C/W' in v for u,v in row):continue
   nums=[(u,float(v)) for u,v in row if re.fullmatch(r'\d+(?:\.\d+)?',v) and 0<float(v)<100]
   label='单列'
   if not nums:continue
   if len(nums)>1:
    cols=[u for u,k,v in words if 5<y-k<50 and pkg and pkg in v.split('/')]
    if len(cols)!=1:continue
    nearest=sorted((abs(u-cols[0]),v) for u,v in nums)
    headers=sorted(set(u for u,k,v in words if 5<y-k<48 and v in ('TO-220','TO-247','TO-220FP','D2PAK','I2PAK','DPAK')))
    if len(nums)==2 and len(headers)>2 and abs(nums[0][0]-(headers[0]+headers[-2])/2)<4 and abs(nums[1][0]-headers[-1])<4:
     value=nums[int(cols[0]==headers[-1])][1]
    elif nearest[0][0]<38 and nearest[1][0]-nearest[0][0]>=10:value=nearest[0][1]
    else:continue
    label=pkg+' 推定列，须核对'
   else:value=nums[0][1]
   return dict(value=value,p=pg.number+1,text=label+' · '+w+' '+' '.join(v for u,v in row))

def decades(mask,choices):
 # Match the irregular position of minor log ticks. Omitted lines are allowed.
 p=mask.mean(0);pos=clusters(p>.25)
 if len(pos)<6:return 0
 def score(k):
  q=(np.arange(k)[:,None]+np.log10(np.arange(1,10))).ravel()/k
  dist=abs(np.array(pos)[:,None]/(len(p)-1)-q)
  return (dist.min(0)<.009).mean()+.6*(dist.min(1)<.009).mean()
 best=max(choices,key=score)
 return best if score(best)>1.05 else min(choices,key=lambda k:abs(k*9+1-len(pos))) if min(abs(k*9+1-len(pos)) for k in choices)<=2 else 0

def envelope(paths,box,st):
 l,t,r,b=box;w=r-l;h=b-t
 x=np.linspace(l+.005*w,r-.005*w,150)
 y=np.full_like(x,-1.)
 for path in paths:
  rc=path['rect']
  if rc.width<.09*w or rc.y1<t-2 or rc.y0>b+2 or rc.x1<l or rc.x0>r:continue
  
  for it in path['items']:
   if it[0] not in ('l','c'):continue
   u,v=it[1];j,k=it[-1]
   if j<u:u,v,j,k=j,k,u,v
   if j<l or u>r or j-u<.2 or v<t-2 or k>b+2:continue
   if not .001<(v-k)/(j-u)<2.2:
    if abs(v-k)>.03 or j-u>.85*w or (st and v>t+2) or (not st and (path['width'] or 0)<1.1):continue
   if it[0]=='c':
    q=np.linspace(0,1,65);a=1-q
    xx,yy=(np.stack([a**3,3*a*a*q,3*a*q*q,q**3]).T@np.array([list(pt) for pt in it[1:]])).T
    if xx[-1]<xx[0]:xx,yy=xx[::-1],yy[::-1]
   else:xx,yy=[u,j],[v,k]
   use=(x>=u)&(x<=j)
   z=np.interp(x[use],xx,yy)
   y[use]=np.maximum(y[use],np.where((z<t-1)|(z>b+1),-1,z))
 # Longest connected ascending path, excluding legend fragments and clipped labels.
 ix=np.flatnonzero(y>=0)
 if len(ix)<72:return
 cost=np.ones(len(ix));prev=np.full(len(ix),-1)
 for m,i in enumerate(ix):
  j=ix[:m];dx=x[i]-x[j];dy=y[j]-y[i]
  ok=(dy>=-1.1)&(dy<2.1*dx+2)&(dx<.14*w)
  scores=np.where(ok,cost[:m]+1-.12*(i-j-1),0)
  if ok.any() and scores.max()>1:prev[m]=scores.argmax();cost[m]=scores.max()
 m=cost.argmax();path=[]
 while m>=0:path.append(ix[m]);m=prev[m]
 path=path[::-1]
 if len(path)<72 or path[0]>10 or path[-1]<97:return
 return x[path],y[path]

def find(pg,st,name=""):
 paths=pg.get_drawings()
 words=[((l+r)/2,(t+b)/2,clean(w).lower()) for l,t,r,b,w,*_ in pg.get_text('words')]
 seen=set()
 for a in sorted(paths,key=lambda v:len(v["items"])):
  l,t,r,b=a['rect'];w=r-l;h=b-t
  if st:
   if not (320<l<398 and 100<t<645 and 118<w<154 and abs(h-w)<5):continue
   cap=''.join(v for x,y,v in words if 290<x<570 and t-49<y<t)
   if 'impedance' not in cap:continue
   codes=re.findall(r'to-?(?:220fp|220|247)|d2pak|i2pak|dpak',cap.replace('²','2'))
   code={'STP':'to220','STW':'to247','STF':'to220fp','STB':'d2pak','STD':'dpak'}.get(name[:3])
   if codes and code and code not in [v.replace('-','') for v in codes]:continue
  else:
   if not 310<w<430 or not 120<h<153 or len(a['items'])>4:continue
   cap=''.join(v for x,y,v in words if l-55<x<r+18 and t-10<y<b+54)
   if 'case' not in cap or 'ambient' in cap or 'impedance' not in cap:continue
  key=tuple(round(q) for q in (l,t,r,b))
  if key in seen:continue
  seen.add(key)
  box=[l,t,r,b]
  line=envelope(paths,box,st)
  if line is None:continue
  x,y=line
  if st:
   im=pg.get_pixmap(matrix=pdf.Matrix(6,6),clip=a['rect'])
   mask=np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width,3).min(2)<241
   nx=decades(mask,[4,5,6]);ny=decades(mask.T[:,::-1],[2,3,4])
   if not ny:
    count=len(clusters(mask.mean(1)>.38))
    ny=next((k for k in (2,3,4) if abs(count-9*k-1)<=1),0)
   if not nx or not ny:continue
   start=[int(v) for x1,y1,v in words if l-14<x1<l+15 and b-3<y1<b+16 and re.fullmatch('-[456]',v)]
   if start and start[0]!=-nx:
    if len(set(start))!=1:continue
    u=start[0]
   else:u=-nx
   bottom=[int(v) for x1,y1,v in words if l-26<x1<l and b-8<y1<b+2 and re.fullmatch('-[1234]',v)]
   top=round((y[-1]-t)*ny/h)
   if top not in (0,1):continue
   if bottom and top-ny!=bottom[0]:continue
   axes=[u,u+nx,top-ny,top];norm=True;method=f'ST · 矢量包络 {nx}×{ny}，端点推定'
  else:
   def exp(x0,y0):
    for x1,y1,v in words:
     if abs(x1-x0)>13 or abs(y1-y0)>5:continue
     if re.fullmatch(r'10-\d',v):return -int(v[-1])
     if re.fullmatch(r'0\.0*1|10*',v):return round(np.log10(float(v)))
   axes=[exp(l,b+9),exp(r,b+9),exp(l-13,b),exp(l-13,t)]
   if None in axes or axes[0]>=-2 or axes[1]<-1 or axes[3]<=axes[2]:continue
   norm='norm' in cap;method='Vishay · 裁剪与共用支路拼接'
   if norm and axes[-1]!=0:continue
  out=pack(pg,box,axes,x,y,norm,method)
  if out:return out

def scan37(doc,brand,name):
 s=scan36(doc,brand)
 if brand=='ST' and s['curve']:
  l,t,r,b=s['curve']['box']
  caption=doc[s['curve']['page']-1].get_text(clip=pdf.Rect(295,t-48,570,t)).upper()
  if '220FP' in caption and name[:3]!='STF':s['curve']=None
 if brand=='ST' and not s['ref']:s['ref']=package_reference(doc,name)
 if brand=='Vishay' and not s['ref']:
  for pg in list(doc)[:4]:
   m=re.search(r'junction-to-case\s+(?:\(drain\)\s+)?TO-247\s+RthJC\s+-\s+([\d.]+)\b',' '.join(clean(pg.get_text()).split()),re.I)
   if m and re.fullmatch(r'\d+(?:\.\d+)?',m[1]):
    s['ref']=dict(value=float(m[1]),p=pg.number+1,text=m[0]);break
 if brand in ('ST','Vishay') and not s['curve']:
  for pg in list(doc)[2:12]:
   if 'impedan' not in pg.get_text().lower():continue
   s['curve']=find(pg,brand=='ST',name)
   if s['curve']:break
 return s

