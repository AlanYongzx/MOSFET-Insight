"""Nonuniform fixed-case Foster integration with temperature feedback, SI units."""
import math
import numpy as np

def transient(o,rc,tc,limit,curve,warn):
 rows=o.get('wave')
 repeat=o.get('repeat',1)
 interpolation=o.get('interp','linear')
 if type(repeat)!=int or repeat<1 or repeat>1000:raise ValueError('重复次数须为 1–1000 的整数')
 if not isinstance(rows,list) or not 2<=len(rows) or len(rows)*repeat>50000:raise ValueError('至少两行，含重复不超过 50000 行')
 if interpolation not in ('linear','hold'):raise ValueError('请选择线性或零阶保持')
 if any(not isinstance(row,list) or len(row) not in (2,3,4) or len(row)!=len(rows[0]) or any(type(v) not in (float,int) or not 0<=v<=1e8 for v in row) for row in rows):
  raise ValueError('输入 2–4 列有限非负数，列数必须一致')
 data=np.zeros((len(rows),4));data[:,:len(rows[0])]=rows
 times=data[:,0];dt=np.diff(times)
 if times[0]!=0 or min(dt)<1e-12:raise ValueError('从 0 开始，时间须严格递增，步长至少 1 ps')
 if curve and (min(dt)<curve['data'][0][0] or times[-1]*repeat>curve['data'][-1][0]):
  warn.append('采样间隔或仿真时长超出曲线时间范围，存在外推')
 coeff=[]
 for k in ('alpha','beta'):
  c=o.get(k,0)
  if type(c) not in (int,float) or not -.02<=c<=.1:raise ValueError('请核对温度系数')
  coeff.append(c)
 alpha,beta=coeff
 R,tau=np.array(rc).T
 y=np.zeros_like(R,dtype=float)
 # P = base + gain * (Tj - Tc)
 slope=data[:,2]*alpha+data[:,3]*beta
 base=data[:,1:].sum(1)+slope*(tc-25)
 if max(slope)*sum(R)>=1:warn.append('局部反馈增益达到 1，长时间维持此功率可能失稳')
 trace=[];energy=0.;steps=0
 def power(state,p):
  tj=tc+float(state.sum())
  if not math.isfinite(tj) or tj>max(limit+500,800):raise ValueError('温升发散或远超模型范围，请减小功率并检查单位')
  if (p[2]>0 and 1+alpha*(tj-25)<0) or (p[3]>0 and 1+beta*(tj-25)<0):raise ValueError('温度系数使分项功率为负，停止计算')
  return p[0]+p[1]*(tj-tc)
 def advance(state,h,p0,right):
  # Exact convolution for first-order hold; solve implicit endpoint algebraically.
  u=h/tau;A=-np.expm1(-u)
  B=1-A/u
  small=u<1e-4;v=u[small];B[small]=v*(.5-v/6+v*v/24)
  w=R*B
  free=(1-A)*state+R*(A-B)*p0
  denom=1-right[1]*w.sum()
  if denom<=.05:return None
  p1=(right[0]+right[1]*free.sum())/denom
  return free+w*p1
 def step(state,t,h,left,right,depth=0):
  nonlocal energy,steps
  steps+=1
  if steps>180000 or depth>40:raise ValueError('波形过长或局部反馈过强，请缩短记录并检查功率单位')
  mid=(left+right)*.5
  p0=power(state,left)
  full=advance(state,h,p0,right)
  if full is not None:
   half=advance(state,h*.5,p0,mid)
   if half is not None:
    pm=power(half,mid)
    end=advance(half,h*.5,pm,right)
    p1=power(end,right)
    # Bound local state error and resolve turning points between original samples.
    curvature=abs((half-.5*(state+end)).sum())
    if np.max(abs(full-end))<=2e-5 and curvature<=.015 and abs(pm-(p0+p1)*.5)<=.001*max(1,p0,p1,pm):
     energy+=h*.25*(p0+2*pm+p1)
     trace.append([t+.5*h,float(pm),tc+float(half.sum())])
     trace.append([t+h,float(p1),tc+float(end.sum())])
     return end
  half=step(state,t,h*.5,left,mid,depth+1)
  return step(half,t+h*.5,h*.5,mid,right,depth+1)
 inputs=np.column_stack([base,slope,data[:,2:]])
 for cycle in range(repeat):
  for i,h in enumerate(dt):
   t=cycle*times[-1]+times[i]
   left=inputs[i];right=inputs[i+1] if interpolation=='linear' else left
   if i==0 or interpolation=='hold':
    trace.append([t,float(power(y,left)),tc+float(y.sum())])
   y=step(y,t,h,left,right)
 peak=max(trace,key=lambda row:row[2])
 if peak[2]>=limit:warn.append('结温达到或超过上限，结果仅作越界诊断')
 return dict(trace=trace,energy=energy,mean=energy/(repeat*times[-1]),peak=peak[2],peakTime=peak[0],final=trace[-1][2],limit=limit,over=peak[2]>=limit,steps=steps,warnings=warn,rc=rc)

