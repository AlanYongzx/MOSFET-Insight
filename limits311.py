"""Independent screening limits, rectangular simultaneous VDS and ID, fixed case."""
from math import expm1,log,exp,isfinite
import re

def interpolate(points,v):
 if len(points)<2 or any(x<=0 or y<=0 or not isfinite(x+y) for x,y in points):return None
 if any(x[0]>=y[0] for x,y in zip(points,points[1:])):return None
 for (x,y),(u,z) in zip(points,points[1:]):
  if x<=v<=u:return y*exp(log(z/y)*log(v/x)/log(u/x))
 return None

def limits(src,o):
 def val(k,lo,hi,optional=False):
  v=o.get(k)
  if optional and v is None:return
  if type(v) not in (int,float) or not isfinite(v) or not lo<=v<=hi:raise ValueError(k+' 数值缺失或超出范围')
  return v
 v=val('v',.000001,1e5);pulse=val('us',.001,1e9);duty=val('duty',0,99.999)/100
 tc=val('tc',-100,300);tj=val('tj',-50,350,True);target=val('target',0,1e6,True)
 scale=val('derate',.01,100)/100
 idx=o.get('frame');frames=src['frames']
 if type(idx)!=int or not 0<=idx<len(frames):raise ValueError('请先选择或手动标定 SOA 图')
 f=frames[idx];branches=f['branches']
 manual=o.get('branch')
 if manual is not None:
  if type(manual)!=int or not 0<=manual<len(branches):raise ValueError('请选择分支')
  us=val('assigned',0,1e12)
  branches=[dict(branches[manual],us=us)]
 if tj is not None and src.get('tj') is not None:tj=min(tj,src['tj'])
 if tj is not None and tj<=tc:raise ValueError('结温上限必须高于起始壳温')
 i=o.get('idmIndex')
 ratings=src['ratings']['IDM']
 rating=ratings[i] if type(i)==int and 0<=i<len(ratings) else None
 maxus=val('maxus',.001,1e12,True);maxd=val('maxd',0,100,True)
 if rating:
  for k,key in [('maxus','maxus'),('maxd','maxd')]:
   limit=rating.get(key)
   if limit is not None:
    if k=='maxus':maxus=min(maxus or limit,limit)
    else:maxd=min(maxd if maxd is not None else limit,limit)
 jc=val('jc',.00001,500,True)
 th=src.get('thermal');vd=src.get('vdss')
 def row(t,d):
  errors=[];notes=[]
  if not vd or v>=abs(vd):errors.append('缺少耐压或 VDS 已达到耐压')
  if not rating:errors.append('未选择相应封装的 IDM')
  if maxus is not None and t>maxus:errors.append('超过 IDM 规定脉宽')
  if maxd is not None and d*100>maxd+1e-10:errors.append('超过 IDM 规定占空比')
  if not maxus or maxd is None:notes.append('IDM 条件需查原表')
  if f.get('boundary')=='JA':errors.append('原图为环境热边界，不能与固定壳温直接合并')
  if not tj:errors.append('缺少结温上限')
  if o.get('confirmed') is not True:errors.append('需核对图线、温度、封装及额定条件')
  if tc>25 and scale>=1:errors.append('热态需输入有依据的 SOA 降额')
  if d:notes.append('周期热估算不证明重复脉冲 SOA')
  if f.get('boundary')=='?':notes.append('请核对原图热边界')
  valid=[q for q in branches if q['us'] is not None and (q['us']==0 or q['us']>=t)]
  branch=min(valid,key=lambda q:q['us'] or 1e15,default=None)
  soa=interpolate(branch['points'],v) if branch else None
  if not branch:errors.append('无匹配或更长脉宽边界')
  elif soa is None:errors.append('超出该分支电压范围')
  elif branch['us']!=t:notes.append('采用下一条更长脉宽或 DC 边界')
  z=None;start=None;thermal=None
  if not th:errors.append('无合格 ZthJC 网络')
  elif th['norm'] and not jc:errors.append('归一化 Zth 缺 RθJC')
  elif not th['lo']*(1-1e-9)<=t<=th['hi']*(1+1e-9):errors.append('脉宽超出 Zth 原图范围')
  else:
   sec=t*1e-6
   z=start=0.
   for r,tau in th['rc']:
    r*=jc if th['norm'] else 1
    val=r*(-expm1(-sec/tau))/(-expm1(-sec/(tau*d)) if d else 1)
    z+=val
    if d:start+=val*exp(-sec*(1/d-1)/tau)
   if tj is not None and z>0:thermal=(tj-tc)/(v*z)
   if d and t/d>th['hi']:notes.append('周期超出原图时域，冷却尾部依赖拟合')
  bounds={'IDM':abs(rating['value']) if rating else None,'SOA':soa*scale if soa else None,'ZthJC':thermal}
  if not thermal and not errors:errors.append('热模型无效')
  lead=None if errors else min(bounds,key=bounds.get)
  imax=bounds[lead] if lead else None
  return dict(us=t,duty=d*100,pick=branch['us'] if branch else None,bounds=bounds,z=z,imax=imax,lead=lead,
    freq=d*1e6/t,margin=imax-target if imax and target is not None else None,
    peak=tc+target*v*z if z and target is not None else None,
    initial=tc+target*v*start if z and target is not None else None,notes=notes,errors=errors)
 rows=[row(pulse,duty)]
 for t in sorted({q['us'] for q in branches if q['us']}|{pulse}):
  for d in sorted({0.,duty}):
   if (t,d)!=(pulse,duty):rows.append(row(t,d))
 return rows

def details(frames,ratings,thermal,custom):
 params=thermal['params']
 for q in ratings['IDM']:
  text=(q['condition']+' '+q['text']).lower().replace('μ','u').replace('µ','u')
  m=re.search(r'(?:duration|width|\bt)\s*(?:≤|<=|=|<)?\s*([\d.]+)\s*(us|ms|ns|s)\b',text)
  if m:q['maxus']=float(m[1])*{'us':1,'ms':1000,'ns':.001,'s':1e6}[m[2]]
  m=re.search(r'duty\s*cycle\s*(?:≤|<=|=|<)?\s*([\d.]+)\s*%',text)
  if m:q['maxd']=float(m[1])
 frames=list(frames)
 for n,payload in custom:
  if payload.get('k')!='Custom' or payload.get('xunit')!='V' or payload.get('unit')!='A' or payload.get('logs')!='xy':continue
  if not payload.get('title','').upper().startswith('SOA'):continue
  frames.append(dict(page=payload['p'],title='手动 · '+payload['title'],ticks=[],context=payload['note'],size=payload['size'],box=payload['box'],axes=payload['axes'],boundary='?',issues=['手动指定脉宽'],method='手动标定',times=[],branches=[dict(us=None,points=payload['points'])]))
 curve=thermal.get('curve');fit=thermal.get('fit')
 net=None
 if curve and fit and fit['rms']<=10 and fit['worst']<=25 and fit['rc'] and all(r>0 and t>0 for r,t in fit['rc']):
  net=dict(norm=curve['normalized'],lo=curve['data'][0][0]*1e6,hi=curve['data'][-1][0]*1e6,rc=fit['rc'],rms=fit['rms'],p=curve['page'])
 return dict(frames=frames,ratings=ratings,thermal=net,vdss=params.get('rated',{}).get('value'),tj=params.get('limit',{}).get('value'),jc=params.get('jc',{}).get('value'),stamp=thermal['stamp'],version=thermal['version'])
