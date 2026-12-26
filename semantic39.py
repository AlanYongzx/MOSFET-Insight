"""Independent of any benchmark labels. Axes remain in the printed units."""
from engine38 import number,ocr,frames as oldframes,render,pdf,np,re
from collections import Counter
import math
from scipy.optimize import linear_sum_assignment

def norm(s):
 return re.sub(r'[\s\x00-\x1f_(){}\[\].,·:–-]','',s.lower().replace('Ω','Ω').replace('μ','µ').replace('−','-'))

def meaning(x,y,title,body,right):
 a,b,c,d,e=map(norm,(x,y,title,body,right))
 def has(s,p):return re.search(p,s)
 X=Y=unit=''
 for pat,key in [('gatecharge|qg','QG'),('junctiontemp|t[v]?j|temperature','TJ'),('vds|drain.*voltage','VDS'),('vgs|gatetosourcevoltage','VGS'),('pulse(duration|width)|tp[s]|time','t'),('drain.*current|ids?a','ID'),('vsd','VSD')]:
  if has(a,pat):X=key;break
 if has(b,'thermalimpedance|zθ|zth') or 'thermalimpedance' in c:
  if has(b+d,'θja|qja|ambient|zja|rja|gja'):Y='ZJA'
  elif has(b+d,'θjc|qjc|case|zjc|rjc|gjc'):Y='ZJC'
  X='t';unit='×' if 'norm' in b else 'K/W'
 elif has(b,'rdson|onresistan|onstateresistan|rdsom') or (not b and 'onresistance' in c):
  Y='RDS'
  unit='×' if has(b,'norm|pu') else 'mΩ' if has(b,'mω|mohm') else 'Ω' if has(b,'ω|ohm') else '×' if 'norm' in c else ''
 elif has(b,'eoss|outputenergy') or ('storedenergy' in c and 'j' in b):Y='Eoss';unit='µJ' if 'µj' in b or 'uj' in b else 'nJ' if 'nj' in b else ''
 elif 'qoss' in b:Y='Qoss';unit='nC' if 'nc' in b else ''
 elif has(b,'capacitance|cpf|cnf|coss') or (has(d,'ciss') and has(d,'crss')):
  Y='Coss' if 'coss' in b and 'eoss' in e+c else 'C'
  unit='nF' if 'nf' in b else 'pF' if 'pf' in b else ''
 elif has(b,'vgsth|threshold'):Y='VTH';unit='V'
 elif has(b,'vgs|gate.*voltage'):Y='VGS';unit='V'
 elif has(b,'drain.*current|ids?a'):Y='ID';unit='A'
 return X,Y,unit

def labels(words,l,t,r,b):
 out=[];inside=[(x,y,w) for x,y,w in words if l-2<x<r+13 and t-2<y<b+1]
 for i,(x,y,w) in enumerate(inside):
  for key in ('Ciss','Coss','Crss','Eoss','Qoss'):
   if norm(w).startswith(key.lower()):out.append([key,x,y])
  v=w.replace('−','-').replace('μ','µ').strip(',;')
  if re.fullmatch('[-+]?\\d+(?:\\.\\d+)?',v) and i+1<len(inside):
   xx,yy,z=inside[i+1]
   if 0<xx-x<25 and abs(yy-y)<4:v+=z.strip(',;')
  m=re.fullmatch(r'(?:[A-Za-z]+=)?([-+]?\d+(?:\.\d+)?)(V|°C|ºC|µA|mA)',v)
  if m:out.append([m[1]+m[2].replace('º','°'),x,y])
 return out
def axis(words,horizontal,l,t,r,b,previous,log,refs=None):
 # Resolve superscripts, narrow minus fragments and thousands separators.
 items=[]
 for x,y,s in words:
  if horizontal:
   if not l-7<x<r+7 or not b+.3<y<b+15:continue
   f=(x-l)/(r-l)
  else:
   if not l-31<x<l-.3 or not t-4<y<b+4:continue
   f=(b-y)/(b-t)
  items.append((f,x,y,s))
 vals=[];powers=[]
 for f,x,y,s in items:
  s=s.replace('−','-').replace('–','-').strip()
  v=number(s)
  if v is None:continue
  if horizontal and any(w in ('-','−','–') and 0<x-i<8 and abs(j-y)<2 for _,i,j,w in items):v=-abs(v)
  if not horizontal and s=='000':continue
  if not horizontal and any(w=='000' and 0<i-x<19 and abs(j-y)<2 for _,i,j,w in items):v*=1000
  if re.fullmatch('10-?[0-9]',s):powers.append((f,int(s[2:])))
  vals.append((f,v))
 if extra:=spaced_powers(items):powers=extra;vals=[]
 if len(powers)>=3 and len(powers)>=len(vals)-1:
  vals=[(x,10.**y) for x,y in powers];log=True
 if len(vals)<3:return previous,log,0
 best=None
 for lg in (True,False):
  if lg and any(y<0 for _,y in vals):continue
  a=[(x,math.log10(y) if lg else y) for x,y in vals if not lg or y>0]
  if len(a)<3:continue
  x,y=np.array(a[:50]).T
  for i,j in zip(*np.where(x[:,None]-x>.39)):
   slope=(y[i]-y[j])/(x[i]-x[j])
   if slope<=0:continue
   ok=abs(x-x[i]-(y-y[i])/slope)<.022
   hits=len(set(y[ok]))
   if hits<3 or np.ptp(x[ok])<.43:continue
   score=(hits,round(float(np.ptp(x[ok])),2),lg==log)
   if best and best[0]>=score:continue
   k,u=np.polyfit(x[ok],y[ok],1);v=u+k
   if lg and (u<-15 or v>15):continue
   step=float(np.median(np.diff(sorted(set(y[ok])))))
   def snap(n):
    for scale in [step,step/2,step/5,step/10]:
     m=round(n/scale)*scale
     if abs(n-m)<.015*k:return m
    return n
   def endpoint(f,v):
    near=[(abs(i-f),j) for i,j in zip(x[ok],y[ok]) if abs(i-f)<.016 and abs(j-v)<.025*k]
    return min(near)[1] if near else (0 if not lg and abs(v)<.03*k and any(abs(a-f)<.04 and b==0 for a,b in vals) else snap(v))
   u=endpoint(0,u);v=endpoint(1,v)
   if u>=v:continue
   best=score,[float('%.7g'%(10.**q if lg else q)) for q in (u,v)],lg,hits
 if best:
  if refs is not None:
   a,b0=best[1]
   if best[2]:a,b0=map(math.log10,(a,b0))
   seen=set()
   for f,v in vals:
    if best[2] and v<=0:continue
    q=math.log10(v) if best[2] else v
    if abs((q-a)/(b0-a)-f)<.035 and v not in seen:
     refs.append([float(f),float(v)]);seen.add(v)
  return best[1:]
 return previous,log,0

def legend(pg,box,words,Y,rgb):
 l,t,r,b=box;W,H=r-l,b-t
 rows=labels(words,l,t,r,b)
 groups={}
 for s,x,y in rows:
  key='cap' if s in ('Ciss','Coss','Crss') else re.sub(r'[-+\d.]','',s)
  if (Y=='C')!=(key=='cap'):continue
  if Y=='RDS' and key not in ('V','°C'):continue
  if Y in ('Eoss','Qoss','Coss','ZJC','ZJA'):continue
  groups.setdefault(key,[]).append((s,x,y))
 if not groups:return []
 key=max(groups,key=lambda k:len(set(z[0] for z in groups[k])))
 rows=groups[key];out=[]
 for s,x,y in rows:
  if any(v['label']==s for v in out):continue
  crop=rgb[max(0,round(4*y)-7):round(4*y)+8,max(0,int(4*x)-198):max(0,int(4*x)-13)].astype(float)
  color=''
  if crop.size:
   # Require a nearby horizontal key, not an arbitrary coloured curve.
   mask=np.ptp(crop,axis=2)>90
   widths=np.sum(mask,axis=1)
   if widths.max()<23 or abs(int(widths.argmax())-7)>5:crop=crop[:0]
  if crop.size:
   ink=crop[np.ptp(crop,axis=2)>90]
   if len(ink)>20:
    freq=Counter(ink.argmax(1));j,count=freq.most_common(1)[0]
    if count>.75*len(ink):color='红绿蓝'[j]
  out.append(dict(label=s,x=round((x-l)/W,4),y=round((y-t)/H,4),color=color))
 if len(out)<2:return []
 if len(set(v['color'] for v in out))!=len(out) or any(not v['color'] for v in out) or np.ptp([v['x'] for v in out])>.12:
  for v in out:v['color']=''
 if key=='cap' and len(out)==3:out.sort(key=lambda v:['Ciss','Coss','Crss'].index(v['label']))
 else:out.sort(key=lambda v:v['y'])
 return out

def analyze(pg,existing=None):
 frames=existing if existing is not None else oldframes(pg)
 W,H=pg.rect.width,pg.rect.height
 rgb=render(pg)
 words=[((l+r)/2,(t+b)/2,w.strip('\x03')) for l,t,r,b,w,*_ in pg.get_text('words')]
 def text(a,b,c,d):
  return ' '.join(s for x,y,s in words if a<x<c and b<y<d)
 for f in frames:
  (l,b),(r,t)=np.array(f['xy'])*[W,H]
  axisX=text(l-10,b,r+22,b+32)
  axisY=text(l-54,t-9,l+1,b+3)
  title=text(l-45,t-36,r+10,t)
  body=text(l,t,r,b)
  right=text(r,t-6,r+50,b)
  ww=words
  if len(norm(axisY))<3 and l>38:
   ax=rgb[round(b*4):round(b*4)+111,round(l*4)-40:round(r*4)+80]
   ay=rgb[round(t*4):round(b*4),max(0,round(l*4)-174):round(l*4)]
   xx=strip_words(rgb,l*4-54,b*4+4,r*4+48,b*4+97)
   yy=strip_words(rgb,l*4-108,t*4-16,l*4-5,b*4+16)
   ww=words+xx+yy
   axisX=' '.join(s for _,_,s in xx) or ocr(ax)
   axisY=ocr(np.rot90(ay,-1))+' '+' '.join(s for _,_,s in yy)
   axisY=re.sub(r'(?i)ros\(on\)','RDS(on)',axisY).replace('@JC','θJC').replace('@JA','θJA')
   axisX=axisX.replace('Vos [V]','VDS [V]')
   axisY=axisY.replace('Ips [A]','IDS [A]')
   f['via']='OCR'
  X,Y,u=meaning(axisX,axisY,title,body,right)
  head=norm(title)
  if not X and 'onresistancevstemperature' in head:X='TJ'
  if not X and 'gatecharge' in head:X='QG';Y='VGS';u='V'
  if not X and 'capacitance' in head and Y=='C':X='VDS'
  rx=[];ry=[]
  x,lx,cx=axis(ww,True,l,t,r,b,f['axes'][:2],'x' in f['logs'],rx)
  y,ly,cy=axis(ww,False,l,t,r,b,f['axes'][2:],'y' in f['logs'],ry)
  if Y=='C' and None in y and not ly and 'capacitance' in head:
   pairs=[(v,number(w)) for a,v,w in ww if l-30<a<l and t<v<b and number(w)!=None]
   if len(pairs)>=4:
    fit=np.polyfit([(b-j)/(b-t) for j,_ in pairs],[v for _,v in pairs],1)
    if fit[0]>0 and abs(fit[1])<.025*fit[0] and all(abs(np.polyval(fit,(b-j)/(b-t))-v)<.02*fit[0] for j,v in pairs):
     y=[0,float('%.2g'%fit[0])];cy=len(pairs)
  if X in ('VDS','ID','QG','VGS') and x[0]!=None and x[1] and not lx and abs(x[0])<.009*x[1]:x[0]=0
  for vals,lg in ((x,lx),(y,ly)):
   if None not in vals and (vals[0]>=vals[1] or lg and vals[0]<=0):vals[:]=[None,None]
  legends=legend(pg,(l,t,r,b),words,Y,rgb)
  flags=[]
  if f['via']=='OCR':
   for start,count,scale in [(0,cx,'x'),(2,cy,'y')]:
    raw=f['axes'][start:start+2]
    selected=x if start==0 else y
    if None in raw or None in selected:continue
    changed=any(abs(a-b)>.05*abs(raw[1]-raw[0]) for a,b in zip(raw,selected)) or (scale in f['logs'])!=(ly if start else lx)
    if changed:
     flags.append(scale.upper()+' 轴 OCR 读数冲突，请核对端点')
     if count<=3:
      selected[:]=raw
      if start:ly=scale in f['logs'];cy=0
      else:lx=scale in f['logs'];cx=0
  if ww is not words and Y=='RDS' and cy==0 and None in y:
   flags.append('纵轴证据不足，不自动外推')
  if not X or not Y or not u:flags.append('量纲待核')
  if not cx or not cy:flags.append('刻度需复核')
  if None in x+y:flags.append('缺刻度')
  if Y=='Coss' and 'eoss' in norm(title+right):flags.append('双纵轴 · 只用左轴')
  if Y=='RDS' and X!='TJ':flags.append('非温度横轴，禁止用作温度曲线')
  from precision310 import fiducials
  f['refs']=fiducials(rgb,[l,t,r,b],W,H,rx if cx else [],ry if cy else [])
  f.update(x=X,y=Y,unit=u,axes=x+y,logs=('x' if lx else '')+('y' if ly else ''),ticks=[cx,cy],legend=legends,flags=flags,evidence=[axisX[:100],axisY[:100]])
 return frames


def bind(branches,legend):
 """One-to-one colour swatch or inline text association with abstention."""
 if not legend or not branches:return
 cap=set(v['label'] for v in legend)=={'Ciss','Coss','Crss'}
 cost=np.full((len(branches),len(legend)),2.)
 why={}
 for i,a in enumerate(branches):
  x,y=np.array(a['points']).T
  l,r,m,n=a['axes']
  def pct(v,a,b,ax):return np.log(v/a)/np.log(b/a) if ax in a_logs else (v-a)/(b-a)
  a_logs=a['logs']
  x=pct(x,l,r,'x');y=1-pct(y,m,n,'y')
  for j,v in enumerate(legend):
   color=v['color']
   if color and color+'线' in a['note'].split(' · ')[-1]:
    cost[i,j]=0;why[i,j]='图例色块';continue
   if color and any(c+'线' in a['note'].split(' · ')[-1] for c in '红绿蓝'):continue
   if cap and len(branches)==3:
    cost[i,j]=.04 if i==j else 2;why[i,j]='电容相对顺序';continue
   if color:continue
   if not cap and len(branches)==len(legend)==2 and abs(legend[0]['y']-legend[1]['y'])>.14 and i==j:
    # Separated inline labels with leader lines can sit far from the curve.
    if abs(np.interp(v['x'],x,y)-v['y'])<.32:
     cost[i,j]=.041;why[i,j]='标注上下位置';continue
   d=abs(np.interp(v['x'],x,y)-v['y'])
   if d<.105 and -.05<v['x']<1.10:
    cost[i,j]=.05+d;why[i,j]='行内标注距离'
 for i,j in zip(*linear_sum_assignment(cost)):
  if cost[i,j]>.16:continue
  if cost[i,j]>.04 and np.sum(cost[:,j]<cost[i,j]+.012)>1:continue
  branches[i].update(label=legend[j]['label'],association=why[i,j])

def suitable(f):
 x,y,u=f.get('x'),f.get('y'),f.get('unit')
 if y=='ID' and x in ('VDS','VGS') and u=='A':return 'ID–'+x+'|A'
 if y=='RDS' and x in ('TJ','ID','VGS') and u in ('×','mΩ','Ω'):return 'RDS(on)|'+('×' if u=='×' else 'mΩ')
 if x=='VDS':
  if y in ('C','Coss') and u in ('pF','nF'):return 'Coss|pF'
  if y=='Eoss' and u in ('µJ','nJ'):return 'Eoss|μJ'
  if y=='Qoss' and u=='nC':return 'Qoss|nC'
 if x=='t' and y in ('ZJA','ZJC') and u in ('×','K/W'):return y+'|'+u

def convert(f):
 f['kind']=suitable(f)
 f['csvOnly']=f.get('y')=='RDS' and f.get('x') in ('ID','VGS')
 f['scale']={'Ω':1000,'nF':1000,'nJ':.001}.get(f.get('unit'),1)
 if f['kind'] and f['scale']!=1:
  f['flags'].append('已换算 '+f['unit']+' → '+f['kind'].split('|')[1])
  for a in f.get('refs',[]):
   if a['axis']=='y':a['value']*=f['scale']
  f['axes'][2:]=[v*f['scale'] if v!=None else None for v in f['axes'][2:]]
 return f


def strip_words(g,l,t,r,b):
 import engine38
 i=max(0,int(l));j=max(0,int(t))
 a=g[j:int(b),i:int(r)]
 if not a.size:return []
 ocr(a,6)
 res=[]
 for line in engine38._api.GetTSVText(0).splitlines():
  f=line.split('\t')
  if len(f)!=12 or f[0]!='5':continue
  x,y,w,h=map(int,f[6:10])
  s=f[-1].strip('“”~|.,>—').rstrip('-')
  if s:res.append(((i+x+w/2)/4,(j+y+h/2)/4,s))
 return res

def spaced_powers(items):
 pairs=[]
 for f,x,y,w in items:
  if w!='10':continue
  near=[(j,k,v) for j,k,h,v in items if 6<k-x<18 and abs(h-y)<5 and re.fullmatch(r'[-−]?[0-9]',v)]
  if len(near)==1:
   j,k,v=near[0];pairs.append(((j+f)/2,int(v.replace('−','-'))))
 return pairs if len(pairs)>=3 and len(set(v for _,v in pairs))==len(pairs) else []




def projected_paths(crop,direction):
 # A chromatic trace can be steeper than the dynamic-programming transition limit.
 from raster32 import layers
 out=[]
 for color,layer in layers(crop):
  if color=='黑':continue
  h,w=layer.shape
  x=[];y=[]
  for j in range(w):
   hits=np.flatnonzero(layer[:,j])
   if not len(hits):continue
   if hits[-1]-hits[0]>.09*h:continue
   x.append(j);y.append(np.median(hits))
  if len(x)<.46*w:continue
  x=np.array(x);y=np.array(y)
  cuts=np.flatnonzero((np.diff(x)>.085*w)|(abs(np.diff(y))>.11*h))+1
  ix=max(np.split(np.arange(len(x)),cuts),key=len)
  x=x[ix];y=y[ix]
  if len(x)<.44*w or np.ptp(x)<.48*w:continue
  if (y[-1]-y[0])*direction<-.08*h:continue
  out.append((color,x,y,y,[],float(len(x)/(x[-1]-x[0]+1))))
 return out


