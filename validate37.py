from app import *
from collections import Counter
import csv,numpy as np
from scipy.integrate import solve_ivp
from electro36 import fit
c=app.test_client()
models=json.loads(Path('audit/model37.json').read_text())
assert len(models)==len(set(s['id'] for s in models.values()))==232
baseline=dict(tc=50,limit=125,period=10,duty=.4,network='manual',rc=[[.2,.001],[.6,.01]],loss='split',v=5,f=100,irms=2,ion=3,ioff=3,id=2,dead=100,block=.5,alpha=.004,beta=.001,gamma=-.001,swing=10,share=.2,rrShare=.5,extra=.05,oss=None,confirm=True)
def post(o):
 return c.post('/thermal/'+s['id'],json=o,headers={'X-Insight':'1'})
rows=[];errs=[];stats=Counter()
for n,s in models.items():
 k=s['id'];assert hashlib.sha256((root/(k+'.pdf')).read_bytes()).hexdigest()==k
 current=c.get('/thermal/'+k).json
 assert current=={key:value for key,value in s.items() if key not in ('id','brand')},n
 pars={k:v['value'] for k,v in s['params'].items()}
 o=dict(baseline,version=s['version'],**{k:v for k,v in pars.items() if k not in ('limit','oss','rated')})
 # Run without invented values first.
 raw=post(dict(o,network='auto'))
 if raw.status_code==200:stats['direct']+=1
 else:assert raw.status_code==400,(n,raw.data)
 missing=[]
 for key,value in [('r',10),('tr',10),('tf',10)]:
  if key not in o:o[key]=value;missing.append(key)
 res=post(o)
 assert res.status_code==200,(n,res.data)
 m=res.json
 assert abs(m['mean']-.4*sum(m['parts'].values()))<1e-10
 assert abs(m['average']-(50+.8*m['mean']))<1e-9
 assert abs(m['minimum']-m['trace'][-1][1])<1e-9
 assert abs(m['driver']-.8*o['q']*.001)<1e-10
 # Independently integrate two states to a periodic solution by repeated load cycles.
 power=m['power']
 state=np.zeros(2);decay=np.exp(-.006/np.array([.001,.01]))
 for _ in range(32):
  end=np.array([.2,.6])*power+(state-np.array([.2,.6])*power)*np.exp(-.004/np.array([.001,.01]))
  state=end*decay
 errs.append(abs(50+sum(end)-m['peak']))
 assert m['minimum']<=m['active']+1e-9 and m['active']<=m['peak']+1e-9
 stats['manual']+=1
 energy=post(dict(o,loss='energy',eon=1,eoff=2,rr=999999,oss=10000,beta=0)).json
 assert abs(energy['parts']['开通能量']-.1)<1e-10 and '恢复分摊' not in energy['parts']
 stats['energy']+=1
 z=s['curve'];h=s.get('fit');a=post(dict(o,network='auto'))
 if z:
  stats['curves']+=1
  assert all(r>0 and t>0 for r,t in h['rc'])
  assert np.min(np.diff(h['prediction']))>=-1e-10
  assert post(dict(o,network='auto',confirm=False)).status_code==400
 if a.status_code==200:
  stats['auto']+=1
  assert z and a.json['trace']
 elif a.status_code!=400:raise AssertionError(n)
 rows.append([n,s['brand'],k,z and z['page'],z and z['method'],z and ('Z/R' if z['normalized'] else 'K/W'),pars.get('jc'),h and len(h['rc']),h and round(h['rms'],4),h and round(h['worst'],4),a.json.get('error','可试算') if z else '无候选',','.join(missing),raw.status_code==200,a.json.get('peak'),m['peak']])
assert max(errs)<1e-8
# Closed form constant-power test. 10 W, 2 K/W and 10 ms time constant.
o=dict(baseline,version=s['version'],alpha=0,beta=0,gamma=0,rc=[[2,.01]],dead=0,r=100,irms=10,extra=0,q=0,tr=0,tf=0,rr=0,oss=0,leak=0)
a=post(o).json
assert abs(a['peak']-(50+20*(1-math.exp(-.4))/(1-math.exp(-1))))<1e-10
integrated=solve_ivp(lambda t,x:(20-x)/.01,(0,.004),[0],rtol=1e-11,atol=1e-12)
assert abs(50+integrated.y[0,-1]-a['trace'][100][2])<1e-8
dc=post(dict(o,network='dc',jc=2,duty=1,alpha=.005)).json
assert abs(dc['peak']-75)<1e-6 and not dc['trace']
assert post(dict(o,limit=51)).json['over']
for wrong in [dict(alpha=.1,duty=1),dict(v=5000),dict(rc=[[-1,1]]),dict(network='dc'),dict(duty=0),dict(dead=1e5),dict(version=-1),dict(r=None),dict(f=None),dict(loss='energy')]:
 assert post(dict(o,**wrong)).status_code in (400,409),wrong
# Independent transcription from IMZA120R007M1H p12.
t,z=np.array(models['IMZA120R007M1H']['curve']['data']).T
ref=-np.expm1(-t[:,None]/np.array([5.13509e-5,8.287695e-4,.009124655,.01965321]))@np.array([.009812464,.02186048,.05340054,.1075602])
err=abs(z/ref-1)*100
assert max(err)<3
stats.update(dict(maxTempDelta=max(errs),refMedian=float(np.median(err)),refMax=float(max(err)),fitMedian=float(np.median([r[8] for r in rows if r[8]!=None]))))
with open('audit/validation37.csv','w',encoding='utf-8-sig',newline='') as file:
 w=csv.writer(file);w.writerow('型号 厂商 SHA256 页码 识别方式 纵轴 Rjc 阶数 留出RMS百分比 最大偏差百分比 自动热网络 测试补值项 无补值试算 自动网络示例峰温 对照网络示例峰温'.split());w.writerows(rows)
Path('audit/stats37.json').write_text(json.dumps(stats,indent=2),'utf8')
print(stats);print(Counter(r[10] for r in rows))
