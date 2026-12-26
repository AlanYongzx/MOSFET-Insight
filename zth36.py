"""Conservative single-pulse ZthJC candidates. Preserve PDF coordinates."""
import re, math
import numpy as np
from parser import clean,pdf
from autoplot import joined,points

def resistance(doc):
 for pg in list(doc)[:5]:
  s=' '.join(clean(pg.get_text()).split())
  for pat in [r'maximum junction-to-case \(drain\) rthjc - ([\d.]+) ',r'max\s*rθjc\s*=\s*([\d.]+)\s*°c/w',r'junction\s*[- ]\s*(?:to[- ])?case\s*(?:thermal resistance|\(drain\))?\s*(?:steady state\s*)?(?:rthjc\s*[- ]*)?([\d.]+)\s*°c/w',r'maximum junction-to-case \(drain\) steady state rthjc [\d.]+ ([\d.]+)\b']:
   m=re.search(pat,s,re.I)
   if m and m[1].count('.')<=1 and m[1]!='.' and 0<float(m[1])<150:return dict(value=float(m[1]),p=pg.number+1,text=m[0])
 return None

def ticks(words,axis):
 for power in (True,False):
  a=[]
  for x,y,w in words:
   if power and re.fullmatch(r'10-?[0-9]',w):v=int(w[2:])
   else:
    try:v=math.log10(float(w.replace('k','E3')))
    except (ValueError,OverflowError):continue
   if -9<=v<=4 and abs(v-round(v))<.001:a.append((x if axis else -y,round(v),y if axis else x))
  a.sort()
  for i,(l,v,b) in enumerate(a):
   if axis and v>-3:continue
   for r,j,h in a[i+1:]:
    if not 19<r-l<140 or j!=v+1 or abs(h-b)>(3 if axis else 10):continue
    group=[(l,v),(r,j)]
    for q,k,t in a:
     if k==group[-1][1]+1 and abs(t-b)<(4 if axis else 11) and abs(q-l-(r-l)*(k-v))<5:group.append((q,k))
    if len(group)>=(4 if axis else 3):yield group,b

def pack(pg,box,axes,x,y,norm,method):
 l,t,r,b=box;u,v,m,n=axes
 z=10.**(m+(b-y)/(b-t)*(n-m))
 if len(z)<10 or z[-1]/z[0]<2 or np.min(np.diff(np.log10(z)))<-.13:return
 if norm and not .76<z[-1]<1.27:return
 if not norm and not .01<z[-1]<150:return
 idx=np.unique(np.linspace(0,len(z)-1,min(len(z),140)).astype(int))
 return dict(page=pg.number+1,size=list(pg.rect)[2:],box=box,axes=[10.**a for a in axes],normalized=norm,method=method,
  xy=np.column_stack([x,y])[idx].tolist(),data=np.column_stack([10.**(u+(x-l)/(r-l)*(v-u)),z])[idx].tolist())

def vector(pg):
 words=[((l+r)/2,(t+b)/2,clean(w)) for l,t,r,b,w,*_ in pg.get_text('words')]
 paths=None
 for gx,base in sorted(ticks(words,True),key=lambda p:-len(p[0])):
  l,u=gx[0];r,v=gx[-1]
  if v>1:continue
  for gy,_ in ticks([(x,y,w) for x,y,w in words if l-32<x<l-1 and base-290<y<base-2],False):
   b,m=gy[0];t,n=gy[-1];b=-b;t=-t
   if not 3<base-b<23:continue
   if any(abs(y-t)<3 and abs(x-l)<3 for x,y,w in words if w=='10' and n==1):continue
   s=''.join(w.lower() for x,y,w in words if l-65<x<r+25 and t-(30 if r-l>300 else 54)<y<b+56)
   if not re.search(r'jc|junction.to.case|junctiontocase|j.c|case|zth|thermalimpedance',s) or re.search('ambient|θja|thja',s):continue
   if paths is None:paths=list(joined(pg.get_drawings()))
   lines=[]
   for a in paths:
    rect=a['rect']
    if rect.width<.65*(r-l) or rect.y0<t-6 or rect.y1>b+6 or rect.x0<l-6 or rect.x1>r+.6*(r-l):continue
    p=points(a)
    if p is None:continue
    x,y=p
    if x[-1]>r+6:
     if 'junction-to-case' not in s:continue
     y=np.r_[y[x<r],np.interp(r,x,y)];x=np.r_[x[x<r],r]
    if y[0]-y[-1]>10 and x[-1]>r-9 and x[0]<l+.25*(r-l) and np.max(np.diff(y))<4:lines.append((x,y))
   if len(lines)<3:continue
   x,y=max(lines,key=lambda p:np.interp(l+.25*(r-l),*p))
   norm='norm' in s
   if norm and n!=0:continue
   out=pack(pg,[l,t,r,b],[u,v,m,n],x,y,norm,'矢量 · 对数刻度')
   if out:return out

def clusters(a):
 ix=np.flatnonzero(a)
 return [round(g.mean()) for g in np.split(ix,np.flatnonzero(np.diff(ix)>1)+1) if g.size]

def gridok(mask,n):
 proj=mask.mean(0)
 # Require major and minor log divisions.
 pos=np.rint((np.arange(n)[:,None]+np.log10(np.arange(1,10)))*(len(proj)-1)/n).astype(int).flatten()
 return np.mean([max(proj[max(0,p-6):p+7])>.32 for p in pos])>.76

def bitmap(pg):
 for info in pg.get_image_info():
  if info['width']<1300 or info['height']<700 or not 1.94<info['width']/info['height']<2.22:continue
  rect=pdf.Rect(info['bbox'])
  if rect.width<320 or rect.width>610 or rect.height>340:continue
  im=pg.get_pixmap(matrix=pdf.Matrix(4,4),clip=rect)
  rgb=np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width,3)
  mask=rgb.min(2)<209
  rows=clusters(mask.mean(1)>.55);cols=clusters(mask.mean(0)>.55)
  if len(rows)<4 or len(cols)<6:continue
  t,b=rows[0],rows[-1];cols=[q for q in cols if .035*im.width<q<.998*im.width]
  rows=[q for q in rows if .006*im.height<q<.992*im.height]
  if len(cols)<6 or len(rows)<4:continue
  t,b=rows[0],rows[-1];l,r=cols[0],cols[-1]
  a=mask[t:b+1,l:r+1];h,w=a.shape
  if h<.7*im.height or w<.73*im.width :continue
  nx=next((k for k in (5,6) if gridok(a,k)),0)
  ny=next((k for k in (3,4) if gridok(a.T[::-1,::-1],k)),0)
  if not nx or not ny:continue
  ink=(rgb[t:b+1,l:r+1].min(2)<155)
  ink[a.mean(1)>.46,:]=False;ink[:,a.mean(0)>.46]=False
  last=h;xx=[];yy=[]
  for i in range(3,w-3,10):
   low=int(min(last+.026*h,h-4,(.43*h if i>.7*w else h)))
   high=int(max((.9/ny)*h,last-.09*h if xx else .57*h))
   ys=[j[-1] for j in (np.flatnonzero(v[high:low]) for v in ink[:,i:i+10].T) if len(j)]
   if len(ys)<2:continue
   last=high+np.median(ys)-1
   xx.append(i+5);yy.append(last)
  if len(xx)<w*.045 or xx[0]>.06*w or xx[-1]<.9*w or max(np.diff(xx))>.12*w:continue
  x=(np.array(xx)+l+im.x)/4;y=(np.array(yy)+t+im.y)/4
  out=pack(pg,[(l+im.x)/4,(t+im.y)/4,(r+im.x)/4,(b+im.y)/4],[-nx,0,1-ny,1],x,y,True,f'栅格 · TI {nx}×{ny} 对数模板，端点推定')
  if out:return out

def scan36(doc,brand):
 ref=resistance(doc)
 for pg in list(doc)[2:18]:
  s=''.join(clean(pg.get_text()).lower().split())
  if not re.search('thermalimpedance|thermalresponse|zth|zθ|thermalrespon|thermalresistancevs|transientthermal|thermalcharacteristic|thermalimpedence',s):continue
  out=stplot(pg) if brand=='ST' else vector(pg)
  if not out and brand=='TI' and ref and 'thermalimpedance' in s:out=bitmap(pg)
  if out:return dict(ref=ref,curve=out)
 return dict(ref=ref,curve=None)


def stplot(pg):
 if 'thermal impedance' not in ' '.join(pg.get_text(clip=pdf.Rect(295,85,570,180)).lower().split()):return
 paths=pg.get_drawings()
 for a in paths:
  l,t,r,b=a['rect']
  if not (320<l<398 and 110<t<205 and 125<r-l<170 and abs((r-l)-(b-t))<2):continue
  # Infer the number of decades from the uneven log-grid spacing.
  im=pg.get_pixmap(matrix=pdf.Matrix(6,6),clip=a['rect'])
  mask=np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width,3).min(2)<235
  if not gridok(mask,5) or not 26<=len(clusters(mask.mean(1)>.32))<=31:continue
  x=np.linspace(l+1,r-1,120);y=np.full_like(x,-1.)
  for path in paths:
   if (path['width'] or 0)<.31 or path['rect'].width<18:continue
   for it in path['items']:
    if it[0] not in ('l','c'):continue
    u,v=it[1];j,k=it[-1]
    if j<u:u,v,j,k=j,k,u,v
    if u<l-2 or j>r+2 or k<t-2 or v>b or j-u<.2 or not .001<(v-k)/(j-u)<2:continue
    ix=(x>=u)&(x<=j)
    if it[0]=='c':
     q=np.linspace(0,1,42);w=1-q
     xx,yy=(np.stack([w**3,3*w*w*q,3*w*q*q,q**3]).T@np.array([list(pt) for pt in it[1:]])).T
     if xx[-1]<xx[0]:xx,yy=xx[::-1],yy[::-1]
     y[ix]=np.maximum(y[ix],np.interp(x[ix],xx,yy))
    else:y[ix]=np.maximum(y[ix],v+(k-v)*(x[ix]-u)/(j-u))
  valid=y>0;x=x[valid];y=y[valid]
  if len(x)<85 or x[0]>l+5 or x[-1]<r-12 or max(np.diff(x))>10:continue
  n=round((y[-1]-t)*3/(b-t))
  if n not in (0,1):continue
  out=pack(pg,[l,t,r,b],[-5,0,n-3,n],x,y,True,'矢量 · ST 5×3 对数模板，端点推定')
  if out:return out




