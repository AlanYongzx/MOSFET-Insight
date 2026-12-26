"""Calibrated figure templates. Profiles contain plot geometry, never sampled series."""
import math,hashlib
import numpy as np
from parser import pdf,lock

# page, figure, plot frame (pt), x/y ranges, log axes, label, vector rank or raster seed windows.
R,C,Q,E='RDS(on)','Coss','Qoss','Eoss'
def cfg(k,p,f,box,axes,note,seed=None,logs='',unit=None,rank=0):
 return dict(k=k,p=p,fig=f,box=box,axes=axes,note=note,seed=seed,logs=logs,rank=rank,
             unit=unit or {R:'×',C:'pF',Q:'nC',E:'μJ'}[k])
profiles={
'C3M0045065K':[
 cfg(R,4,4,(347,330.9,572,480.2),(-50,175,0,2),'归一化 · 15 V / 17.6 A'),
 *[cfg(R,4,6,(348.4,542.5,571.9,693.9),(-50,175,0,160),f'{v} V / 17.6 A',unit='mΩ',rank=i) for i,v in enumerate([11,13,15])],
 cfg(C,6,18,(361.77,535.6,577.71,686.8),(0,650,1,1e4),'25 °C · 1 MHz',logs='y',rank=1),
 cfg(E,6,16,(352.1,319.4,575.3,469.7),(0,700,0,25),'输出电容储能')],
'IMZA65R050M2H':[
 cfg(R,9,8,(348.1,496.1,562.6,734.6),(-50,175,.5,2),'归一化 · 18 V / 18.2 A',(349,562,660,554)),
 cfg(C,11,15,(81.1,493.4,295.4,732.2),(0,650,1,1e4),'0 V · 250 kHz',(81.5,295,556,627),'y'),
 cfg(Q,12,17,(81.2,137.4,295.6,376.5),(0,650,0,60),'输出电荷',(81.5,295,373,151)),
 cfg(E,11,16,(347.2,493.4,561.4,732.2),(0,650,0,15),'输出电容储能',(348,561,732,520))],
'IPT012N08N5':[
 *[cfg(R,9,9,(85,160.2,293.5,376.7),(-60,180,0,2.5),t+' · 10 V / 150 A',unit='mΩ',rank=i) for i,t in enumerate(['Max','Typ'])],
 cfg(C,9,11,(85.8,476.5,295.4,693.3),(0,60,10,1e5),'0 V · 1 MHz',logs='y',rank=1)],
'IRF3205PbF':[
 cfg(R,3,4,(366.1,468.1,576.6,678.8),(-60,180,0,2.5),'归一化 · 10 V / 107 A',(370,573,625,493)),
 cfg(C,4,5,(50.6,112.6,264,315.2),(1,100,0,6000),'0 V · 1 MHz',(51,226,190,297),'x')],
'IRF100P218':[
 cfg(R,8,9,(81,122.7,297,364),(-75,175,.5,2),'归一化 · 10 V / 100 A',(98,296.5,333,145)),
 cfg(C,8,11,(81,474.6,297,715.6),(0,100,10,1e5),'0 V · 1 MHz',(81.5,296,517,571),'y')],
'IRF100P219':[
 cfg(R,9,9,(85,160.2,293.5,376.7),(-75,200,.4,2.4),'归一化 · 10 V / ID 见原图'),
 cfg(C,9,11,(85.8,476.5,293.2,693.3),(0,100,10,1e5),'0 V · 1 MHz',logs='y',rank=1)],
'IRFP4368PbF':[
 cfg(R,3,4,(367.9,279.5,528.2,440.4),(-60,180,.5,2.5),'归一化 · 10 V / 195 A',(371,525,432,300)),
 cfg(C,3,5,(84.5,523.5,246.3,685.9),(1,100,100,1e6),'0 V · 1 MHz',(85,236.5,600,639),'xy'),
 cfg(E,4,11,(84.5,527.2,245.5,688.5),(10,80,0,6),'输出电容储能',(109,232.6,688,549))],
'IRFP7530PbF':[
 cfg(R,4,6,(394.5,284.5,565.8,455.7),(-60,180,.4,2.4),'归一化 · 10 V / 100 A',(398,562,435,304)),
 cfg(C,4,7,(90.5,522.8,261.8,694.3),(.1,100,100,1e6),'0 V · 1 MHz',(91,249,615,652),'xy'),
 cfg(E,5,12,(375.5,282,546,452.9),(0,60,0,2),'输出电容储能',(376,535.7,453,290))]
}
def vector(page,c):
 l,t,r,b=c['box'];paths=[]
 for a in page.get_drawings():
  rect=a['rect'];items=a['items']
  if not (len(items)>=20 and .6<(a['width'] or 0)<2 and rect.width>.65*(r-l) and rect.x0>=l-6 and rect.x1<r+6 and rect.y0>=t-2 and rect.y1<=b+2):continue
  pts=[]
  for seg in items:
   if seg[0]=='l':pts.extend([tuple(seg[1]),tuple(seg[2])])
   elif seg[0]=='c':
    z=np.array([list(p) for p in seg[1:]])
    for u in np.linspace(0,1,9):
     v=1-u;pts.append([v**3,3*u*v*v,3*u*u*v,u**3]@z)
  if pts:
   a=np.array(pts)
   if (np.diff(a[:,0])<-.05).sum()>2:continue
   paths.append(a)
 a=sorted(paths,key=lambda z:np.median(z[:,1]))[c['rank']]
 x,ix=np.unique(a[:,0],return_index=True)
 # Clip paths that extend outside the printed frame.
 x0=max(x[0],l);x1=min(x[-1],r)
 samples=np.unique(np.r_[x0,x[(x>x0)&(x<x1)],x1])
 if abs(samples[0]-l)<.05:samples[0]=l
 if abs(samples[-1]-r)<.25:samples[-1]=r
 return samples,np.interp(samples,x,a[ix,1])

def raster(page,c):
 # Suppress grid lines, then track the darkest continuous path with an L1
 # transition cost. Interpolate through labels only between observed points.
 left,top,right,bot=c['box'];x0,x1,y0,y1=c['seed'];s=4
 im=page.get_pixmap(matrix=pdf.Matrix(s,s),clip=pdf.Rect(left,top,right,bot),colorspace=pdf.csGRAY)
 ink=1-np.frombuffer(im.samples,np.uint8).reshape(im.height,im.width).astype(float)/255
 x=np.arange(im.width)+im.x+.5;y=np.arange(im.height)+im.y+.5
 valid=(x>=x0*s)&(x<=x1*s)
 grid=np.maximum(np.quantile(ink,.55,axis=1)[:,None],np.quantile(ink,.55,axis=0)[None,:])
 ink=np.maximum(0,ink-grid)[:,valid];x=x[valid]
 ink[ink<.34]=0
 cost=sum(np.roll(ink,j,axis=0) for j in range(-2,3))/5
 cost[:3]=0;cost[-3:]=0
 if c['k']==C:
  cost[(y>max(y0,y1)*s+10)|(y<min(y0,y1)*s-10)]=0
  if c['logs']=='xy':
   center=np.linspace(y0,y1,len(x))*s
   if c['fig']==7:
    # The upper of two close traces is Coss. Reject the lower Crss band.
    center-=6*s*np.sin(np.linspace(0,np.pi,len(x)))
   cost-=.025*abs(y[:,None]-center)/s
   cost[abs(y[:,None]-center)>s*4]=0
  gap={15:(195,215),7:(174,196),5:(139,159) if c['logs']=='xy' else (115,141)}.get(c['fig'])
  if gap:cost[:,(x/s>gap[0])&(x/s<gap[1])]=0
 k=np.arange(len(y));slope=.115
 score=-abs(y-y0*s)*.8
 back=[]
 for col in cost.T:
  a=score+k*slope;b=score-k*slope
  f=np.maximum.accumulate(a);g=np.maximum.accumulate(b[::-1])[::-1]
  lo=np.maximum.accumulate(np.where(a==f,k,0))
  hi=np.minimum.accumulate(np.where(b==g,k,len(k))[::-1])[::-1]
  back.append(np.where(f-k*slope>g+k*slope,lo,hi))
  score=np.maximum(f-k*slope,g+k*slope)+col
 j=np.argmax(score-abs(y-y1*s)*.8);path=[]
 for i in range(len(x)-1,-1,-1):
  if cost[j,i]>.16:
   a=max(0,j-5);z=ink[a:j+6,i]
   path.append((x[i]/s,np.average(y[a:j+6],weights=z)/s))
  j=back[i][j]
 if len(path)<len(x)*.32:raise ValueError('线条覆盖不足')
 px,py=np.array(path[::-1]).T
 # Robust local line fit removes isolated grid crossings.
 xx=np.linspace(px[0],px[-1],int(px[-1]-px[0])+1)
 yy=[]
 for u in xx:
  win=abs(px-u)<2.2
  yy.append(np.median(py[win]) if win.any() else np.interp(u,px,py))
 yy=np.array(yy)
 if c['k'] in (Q,E):yy=np.minimum.accumulate(yy)
 if c['k']==C:yy=np.maximum.accumulate(yy)
 return xx,yy

def digitize(page,c):
 l,t,r,b=c['box'];a,z,m,n=c['axes']
 x,y=(raster if c['seed'] else vector)(page,c)
 def scale(fr,lo,hi,axis):
  return lo*(hi/lo)**fr if axis in c['logs'] else lo+(hi-lo)*fr
 X=scale((x-l)/(r-l),a,z,'x');Y=scale((b-y)/(b-t),m,n,'y')
 if len(X)<8 or not np.all(np.isfinite(Y)) or min(Y)<0:raise ValueError('无法提取')
 return dict(**{k:v for k,v in c.items() if k not in ('rank','seed')},method='像素追踪' if c['seed'] else '矢量路径',
             size=[page.rect.width,page.rect.height],points=np.round(np.c_[X,Y],7).tolist())

def integrate(curve,k):
 xy=np.array(curve['points']);x,y=xy.T
 # Exact integrals for piecewise linear capacitance in physical units.
 h=np.diff(x);dq=h*(y[:-1]+y[1:])/2
 de=x[:-1]*dq+h*h*(y[:-1]+2*y[1:])/6
 v=np.cumsum(dq/1000 if k==Q else de/1e6)
 return dict(curve,k=k,unit='nC' if k==Q else 'μJ',method='Coss 积分',logs='',base=x[0],
             points=np.round(np.c_[x,np.r_[0,v]],8).tolist())

# Match figure pages independently of filename and PDF metadata.
page_text={
'C3M0045065K':{4:'981cf49b4b77',6:'8f431cb8d2c4'},
'IMZA65R050M2H':{9:'1e86662089c7',11:'eb62f68f7f11',12:'901dd0dfbe06'},
'IPT012N08N5':{9:'448bb2ddfaa3'},
'IRF3205PbF':{3:'7189f71ef09b',4:'be3964cf42a0'},
'IRF100P218':{8:'fd5cfded9320'},
'IRF100P219':{9:'57f88722346a'},
'IRFP4368PbF':{3:'8ac828ed9297',4:'f96933a91ddf'},
'IRFP7530PbF':{4:'b493bd8e0d1d',5:'7123983e1fe2'}}
def extract(path,name,items=None):
 out=[];errors=[];suggestions=[];pages=[];sic=False
 with lock,pdf.open(path) as doc:
  for c in profiles.get(name,[]):
   try:
    p=c['p'];pg=doc[p-1]
    if hashlib.sha256(pg.get_text().encode()).hexdigest()[:12]!=page_text[name][p]:raise ValueError('版式不同')
    out.append(digitize(pg,c))
   except (ValueError,RuntimeError,IndexError):
    errors.append(f"P.{c['p']} 图 {c['fig']} 版式或曲线不匹配")
  if not out:
   from autoplot import scan
   suggestions,pages=scan(doc)
   from raster32 import recover
   suggestions.extend(recover(doc,suggestions))
  if not out and 'coolsic' in doc[0].get_text().lower():
   try:
    sic=True
    from sic310 import scan as sic_scan
    extra,located=sic_scan(doc)
    for candidate in extra:
     if not any(r['k']==candidate['k'] for r in suggestions):suggestions.append(candidate)
    pages=located+[row for row in pages if row[0] not in {p for p,_ in located}]
   except Exception as e:
    errors.append('SiC 图像识别未完成，请手动选择原图 · '+type(e).__name__)
  from output33 import recover33
  suggestions.extend(recover33(doc,out+suggestions))
  from recovery35 import recover35
  suggestions.extend(recover35(doc,out+suggestions))
  if sic:
   from sic310 import screen
   suggestions=screen(suggestions,items or [],errors)
   for number,keys in pages:
    for kind,module in [('Coss','siclog'),('Eoss','sicenergy')]:
     if kind not in keys or any(s['k']==kind for s in suggestions):continue
     try:
      recover_extra=__import__(module).recover
      suggestions.extend(screen(recover_extra(doc[number-1],keys),items or [],errors))
     except Exception as e:
      errors.append(f'P.{number} {kind} 需人工核对 · '+type(e).__name__)
 for r in list(out):
  if r['k']==C:out.extend(integrate(r,k) for k in (Q,E))
 return dict(series=out,suggestions=suggestions,pages=pages,errors=sorted(set(errors)),sicVersion=9)
