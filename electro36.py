"""Switch-cycle averaged losses, periodic rectangular burst, fixed case."""
import numpy as np
from scipy.optimize import nnls
import math

def fit(curve):
 t,z=np.asarray(curve['data']).T
 if np.any(np.diff(t)<=0) or min(z)<=0:raise ValueError('Zth 数据异常')
 tau=np.geomspace(t[0]/4,t[-1]*1.5,32)
 h=-np.expm1(-t[:,None]/tau)
 test=np.arange(len(t))%4==2
 a=h[~test]/z[~test,None]
 if curve['normalized']:a=np.vstack([a,np.ones(len(tau))*12])
 b=np.ones(len(a))
 if curve['normalized']:b[-1]=12
 r=nnls(a,b,maxiter=3000)[0]
 keep=r>sum(r)*1e-6
 r[~keep]=0
 if curve['normalized']:r/=r.sum()
 pred=h@r;error=np.abs(pred/z-1)*100
 return dict(rc=np.column_stack([r[keep],tau[keep]]).tolist(),prediction=pred.tolist(),rms=float(np.mean(error[test]**2)**.5),worst=float(max(error)),hold=int(sum(test)))

mapping={'r':'RDS(on)','tr':'tr','tf':'tf','q':'Qg','rr':'Qrr','vf':'VSD','leak':'IDSS','eon':'Eon','eoff':'Eoff','oss':'Eoss','rated':'VDSS','limit':'TJ','jc':'RθJC'}
def params(d):
 out={}
 for k,s in mapping.items():
  for a in d['items']:
   if a['k']!=s or (a.get('conflict') and not a.get('original')):continue
   order=[2] if k=='limit' else [2,1] if k in ('r','jc') else [1,2,0] if k=='rated' else [1,2]
   j=next((i for i in order if a['vals'][i]!=None),None)
   if j is not None:
    out[k]=dict(value=a['vals'][j],p=a['p'],text=s+' '+['Min','Typ','Max'][j]+' '+str(a['vals'][j])+' '+a['u']+' '+str(a.get('c','')))
    break
 return out

def solve(o,src):
 if not isinstance(o,dict):raise ValueError('输入应为对象')
 def val(k,lo=0,hi=1e7):
  x=o.get(k)
  if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi:raise ValueError(f'{k} 缺失或超出范围 [{lo}, {hi}]')
  return x
 warn=[]
 def optional(k):
  if o.get(k)==None:warn.append({'oss':'电容耗散','vf':'二极管压降','leak':'漏电流','rr':'恢复电荷'}[k]+' 缺失，未计入');return 0
  return val(k)
 wave='wave' in o
 tc=val('tc',-100,300)
 if not wave:
  v=val('v',.001,5000);f=val('f',.001,1e5)*1000
  if 'rated' in src['params'] and v>=abs(src['params']['rated']['value']):raise ValueError('母线达到或超过 VDSS')
  T=val('period',.000001,1e8)*.001;D=val('duty',.000001,1)
  ton=T*D;off=T-ton
 limit=val('limit',-50,350)
 if 'limit' in src['params']:limit=min(limit,src['params']['limit']['value'])
 if tc>=limit:raise ValueError('壳温已达到温度上限')
 mode=o.get('network');curve=src.get('curve')
 if mode=='auto':
  if not curve or not src.get('fit') or o.get('confirm') is not True:raise ValueError('请核对单脉冲曲线、端点和热边界并确认')
  fitdata=src['fit']
  if fitdata['rms']>10 or fitdata['worst']>25:raise ValueError('拟合残差过大，请改用手工网络')
  rc=fitdata['rc'];scale=val('jc',.00001,500) if curve['normalized'] else 1
  rc=[[r*scale,t] for r,t in rc]
  if not curve['normalized']:
   reference=val('jc',.00001,500) if o.get('jc') is not None else src['params'].get('jc',{}).get('value')
   if not reference:warn.append('绝对曲线缺少独立 RθJC 对照')
   elif abs(sum(r for r,t in rc)/reference-1)>.25:raise ValueError('拟合总热阻与 RθJC 不符，请复核')
  if not wave and any(t and not curve['data'][0][0]<=t<=curve['data'][-1][0] for t in (ton,off)):warn.append('脉宽或间隔超出数字化时间范围，存在外推')
 elif mode=='manual':rc=o.get('rc')
 elif mode=='dc':
  if wave:raise ValueError('瞬态计算需要自动或手工 Foster 网络')
  if D!=1:raise ValueError('稳态热阻仅支持连续负载，占空比须为 1')
  rc=[[val('jc',.00001,500),1]]
 else:raise ValueError('请选择热模型')
 if not isinstance(rc,list) or not 1<=len(rc)<=40 or any(not isinstance(pair,list) or len(pair)!=2 or any(type(x) not in (float,int) or not 1e-14<x<1e8 for x in pair) for pair in rc):raise ValueError('热网络需 1–40 行正数 R、τ')
 R,tau=np.array(rc).T
 if sum(R)>500:raise ValueError('总热阻异常')
 if wave:
  from transient37 import transient
  return transient(o,rc,tc,limit,curve if mode=='auto' else None,warn)
 if ton*f<1:raise ValueError('负载脉冲不足一个开关周期')
 if ton*f<10:warn.append('有效开关周期不足 10 个，周期平均模型误差可能较大')
 dead=val('dead')*1e-9
 if dead*f>=1:raise ValueError('二极管导通时间须小于开关周期')
 pg=val('q')*val('swing')*f*1e-9;share=val('share',0,1)
 base=val('r',1e-6)*.001*val('irms')**2
 diode=val('id')*dead*f*(optional('vf') if dead else 0)
 cond=val('alpha',-.02,.1);sw=val('beta',-.02,.1);vfT=val('gamma',-.1,.1)
 if o.get('loss')=='energy':
  switching={'开通能量':val('eon')*1e-6*f,'关断能量':val('eoff')*1e-6*f}
 elif o.get('loss')=='split':
  switching={'开通交叠':.5*v*val('ion')*val('tr')*1e-9*f,'关断交叠':.5*v*val('ioff')*val('tf')*1e-9*f,
   '恢复分摊':v*optional('rr')*val('rrShare',0,1)*1e-9*f,'输出电容耗散':optional('oss')*1e-6*f}
 else:raise ValueError('请选择损耗模式')
 const={'内部栅阻':pg*share,'阻断漏电':v*optional('leak')*1e-6*val('block',0,1),'附加能量':val('extra')*1e-6*f}
 if dead*f+o['block']>1+1e-10:raise ValueError('阻断与二极管导通占比之和超限')
 def losses(temp):
  dt=temp-25
  powers={'沟道导通':base*(1+cond*dt),'二极管':diode*(1+vfT*dt),**{k:p*(1+sw*dt) for k,p in switching.items()},**const}
  if min(powers.values())<0:raise ValueError('线性温度模型越界，请检查系数')
  return powers
 a=-np.expm1(-ton/tau)
 hi=R*a/(-np.expm1(-T/tau));lo=hi*np.exp(-off/tau)
 avg=float(sum(R+(lo-R)*(a*tau/ton)))
 slope=base*cond+diode*vfT+sum(switching.values())*sw
 if avg*slope>=1:raise ValueError('电热正反馈增益 ≥ 1，模型无稳定解')
 temp=tc
 for i in range(500):
  parts=losses(temp);power=sum(parts.values());target=tc+avg*power
  if abs(target-temp)<1e-7:break
  temp+=(target-temp)*min(.85,1/(1-avg*slope))
 else:raise ValueError('电热迭代未收敛')
 peak=float(tc+sum(hi)*power)
 if peak>=limit:warn.append('峰值结温达到或超过上限，结果仅作越界诊断')
 trace=[]
 if mode!='dc':
  for u in np.linspace(0,ton,101):
   b=-np.expm1(-u/tau)
   trace.append([u*1000,tc+sum(lo+(R-lo)*b)*power,tc+sum(R*b)*power])
  if off:
   for u in np.linspace(0,off,101)[1:]:
    b=np.exp(-u/tau)
    trace.append([(ton+u)*1000,tc+sum(hi*b)*power,tc+sum(R*a*b)*power])
 return dict(parts=parts,power=power,driver=pg*(1-share),mean=power*D,peak=peak,minimum=float(tc+sum(lo)*power),active=temp,average=float(tc+sum(R)*power*D),trace=trace,rc=[] if mode=='dc' else rc,limit=limit,over=peak>=limit,iterations=i+1,gain=avg*slope,warnings=warn)


