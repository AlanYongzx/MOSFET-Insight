from app import *
import numpy as np,csv
from scipy.integrate import solve_ivp
from collections import Counter
models=json.load(open('audit/model37.json'))
client=app.test_client()
def post(o):
 return client.post('/thermal/'+s['id'],json=o,headers={'X-Insight':'1'})
rows=[];comp=[];stats=Counter()
wave=[[0,0,0,0],[.0001,1,6,2],[.0004,1,5,4],[.00041,0,0,0],[.001,0,0,0],[.0012,2,12,4],[.002,1,7,3],[.0025,0,0,0],[.005,0,0,0]]
def independent(a,o):
 # Solve the continuous coupled ODE independently, piece by piece.
 R,tau=np.array(a['rc']).T
 state=np.zeros(len(R)+1);maxerr=0
 trace=np.array(a['trace'])
 for j in range(o['repeat']):
  for u,v in zip(wave,wave[1:]):
   p=np.array(u[1:]);dp=np.array(v[1:])-p;h=v[0]-u[0]
   def rhs(x,y):
    base,cond,sw=p+dp*(x/h)
    temp=o['tc']+sum(y[:-1])
    power=base+cond*(1+o['alpha']*(temp-25))+sw*(1+o['beta']*(temp-25))
    return np.r_[(power*R-y[:-1])/tau,power]
   sol=solve_ivp(rhs,(0,h),state,method='Radau',atol=2e-10,rtol=2e-9,dense_output=True)
   assert sol.success
   state=sol.y[:,-1]
   idx=trace[:,0]-(j*wave[-1][0]+u[0]);ok=(idx>=0)&(idx<=h)
   maxerr=max(maxerr,float(np.max(abs(trace[ok,2]-o['tc']-sol.sol(idx[ok])[:-1].sum(0)))))
 return [maxerr,abs(float(state[-1])-a['energy'])]
for i,(n,s) in enumerate(models.items()):
 ref=s['params'].get('jc',{}).get('value')
 o=dict(tc=50,limit=125,network='auto',jc=ref,version=s['version'],confirm=True,interp='linear',wave=wave,repeat=2,alpha=.005,beta=.001)
 res=post(o)
 if res.status_code==200:
  stats['auto']+=1
  a=res.json
  assert abs(a['trace'][-1][0]-.01)<1e-12 and a['peak']>=a['final'] and a['energy']>0
  if n in ['STP8NK80Z','STW40N65M2','IRF540','CSD19536KCS','IMW65R048M1H','SIR680ADP']:
   comp.append([n,*independent(a,o)])
  rows.append([n,s['brand'],a['peak'],a['final'],a['energy'],' / '.join(a['warnings'])])
 else:
  assert res.status_code==400,(n,res.data)
  rows.append([n,s['brand'],None,None,None,res.json['error']])
 # Controlled RCs vary across 232 tests, including nonuniform steps.
 r=.2+i/250;tau=.0003+i*.00001
 o.update(network='manual',rc=[[r,tau]],interp='hold',wave=[[0,10],[.0003,0],[.002,0]],repeat=5)
 a=post(o).json
 peak=50+10*r*(1-math.exp(-.0003/tau))*(1-math.exp(-.01/tau))/(1-math.exp(-.002/tau))
 assert abs(peak-a['peak'])<1e-8 and abs(a['energy']-.015)<1e-11
 o.update(wave=wave,interp='linear',repeat=1)
 m=post(o).json
 assert m['peak']>50 and m['final']<m['peak']
 stats['controlled']+=1
assert len(comp)>=5 and max(v[1] for v in comp)<.01 and max(v[2] for v in comp)<1e-5,comp
for wrong in [dict(wave=[]),dict(wave=[[0,1],[0,2]]),dict(wave=[[0,1],[.1,-1]]),dict(wave=[[0,1],[.1,2,3]]),dict(network='dc'),dict(interp='invalid'),dict(repeat=0),dict(repeat=1001),dict(alpha=None),dict(rc=[[0,1]])]:
 assert post(dict(o,**wrong)).status_code==400,wrong
long=post(dict(o,wave=[[i*1e-6,1+math.sin(i/50)] for i in range(5000)]))
assert long.status_code==200
with open('audit/pulse37.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['型号','厂商','峰值°C','最终°C','能量J','提示或阻断原因']);w.writerows(rows)
Path('audit/pulse37.json').write_text(json.dumps(dict(stats=stats,compare=comp),indent=2),'utf8')
print(stats,comp)
