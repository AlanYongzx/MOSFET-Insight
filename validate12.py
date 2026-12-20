"""Reparse the eight local PDFs, call actual browser math in Node and check against bisection and quadrature."""
import json,subprocess
from samples import files,Path
from curves import extract
from parser import parse
import numpy as np
from math import isclose
docs=[]
for f in files:
 doc=parse(f.read_bytes())
 series=extract(f,doc['name'])['series']
 docs.append(dict(doc=doc,series=series))
assert len(docs)==8
answers=json.loads(subprocess.run(['node','test12.cjs'],input=json.dumps(docs).encode(),stdout=subprocess.PIPE,check=True).stdout)
def root(fn,lo,hi):
 assert fn(lo)<=0<=fn(hi)
 for _ in range(65):
  mid=(lo+hi)/2
  if fn(mid)<0:lo=mid
  else:hi=mid
 return (hi+lo)/2
def value(s,t):
 x,y=np.array(s['points']).T
 assert x[0]<=t<=x[-1]
 return float(np.interp(t,x,y))
def line(values):
 return '<tr>'+''.join('<td>'+str(round(v,5) if isinstance(v,float) else v)+'</td>' for v in values)+'</tr>'
rows=zr=details=charge_detail=''
nt=nz=0;maxT=maxD=0
for j,(a,d) in enumerate(zip(answers,docs)):
 name=a['name'];print(name,len(a['heats']),len(a['sweeps']))
 assert name==d['doc']['name']
 series=d['series']
 def curves(k):return [s for s in series if s['k']==k]
 for h in a['heats']:
  o,r=h['o'],h['r']
  s=next(s for s in curves('RDS(on)') if s['note']==h['curve'])
  base=h['base']
  if s['unit']=='mΩ':assert abs(base-value(s,25))<1e-8
  else:assert base in [v for i in d['doc']['items'] if i['k']=='RDS(on)' for v in i['vals']]
  def ron(t):return value(s,t)*(1 if s['unit']=='mΩ' else base/value(s,25))
  def power(t):return o['rms']**2*ron(t)*.001
  theta=o['jc']+(o['cs']+o['sa'] if o['mode']=='ambient' else 0)
  t=o['ref'] if o['mode']=='fixed' else root(lambda t:t-o['ref']-theta*(power(t)+o['other']),o['ref'],90)
  maxT=max(maxT,abs(t-r['t']))
  assert abs(t-r['t'])<2e-6 and abs(power(t)-r['p'])<1e-6 and abs(ron(t)-r['r'])<1e-5
  nt+=1;details+=line([name,h['curve'],base,o['mode'],r['t'],t,r['r'],r['p']])
 r=a['heats'][0]['r']
 assert abs(r['r25']-[45,50,1,8,1.1,1.4,1.46,1.65][j])<.02
 rows+=line([name,r['r25'],r['r'],r['p25'],r['p'],r['t'],r['margin'],len(r['trace'])])
 for z in a['sweeps']:
  o,r=z['cfg'],z['r']
  q=curves('Qoss')[o['source']]
  single=value(q,o['bus'])
  if q.get('base',0)>0:
   if o['fill']=='known':single+=o['low']
   if o['fill']=='estimate':single+=curves('Coss')[0]['points'][0][1]*q['base']*.001
  need=(single*2*o['parallel']*1e-9+o['cp']*1e-12*o['bus'])*1e9
  dt=o['dead']-o['reserve']
  def integral(t,i):
   seconds=np.linspace(0,t*1e-9,11)
   return np.trapezoid(i+o['slope']*1e6*seconds,seconds)*1e9
  imax=root(lambda i:integral(dt,i)-need,0,100)
  imin=max(imax,-o['slope']*dt*.001)
  tc=root(lambda t:integral(t,o['current'])-need,0,1500)
  maxD=max(maxD,abs(tc-r['tc']))
  assert abs(r['need']-need)<1e-6 and abs(imin-r['min'])<1e-7 and abs(tc+o['reserve']-r['requested'])<1e-6
  assert abs(r['available']-integral(dt,o['current']))<1e-7
  nz+=1;charge_detail+=line([name,q['method'],o['fill'],o['slope'],o['parallel'],need,r['min'],tc,r['tc']])
 z=a['sweeps'][0];r=z['r']
 zr+=line([name,z['cfg']['bus'],r['basis'],r['need'],r['min'],r['requested'],r['status']])
print(nt,nz,maxT,maxD)
html=f"""<!doctype html><meta charset=utf-8><title>V1.2 热设计与 ZVS 验证</title>
<style>body{{font:15px/1.7 system-ui;max-width:1180px;margin:40px auto;padding:0 20px;color:#183748}}strong,h2{{color:#007968}}td,th{{text-align:left;padding:9px;border-bottom:1px solid #dfe6ee}}th{{background:#edf6f6}}table{{border-collapse:collapse;width:100%;font-size:14px}}tr:hover{{background:#f6fafb}}details{{overflow:auto}}summary{{cursor:pointer;color:#08776c;margin:18px 0}}</style>
<h1>MOSFET Insight V1.2　热设计与 ZVS 验证</h1>
<p>从原始 8 份 PDF 重新提取曲线，在 Node 中执行网页相同的 JavaScript 模型。Python 对同一组输入与曲线用二分法求热平衡，用离散积分及二分法反求电流与换流时间。<strong>{nt} 组热计算、{nz} 组电荷计算通过</strong>。最大结温差 {maxT:.3g} °C，最大换流时间差 {maxD:.3g} ns。差值只体现数值算法一致性，不验证器件、曲线精度或物理模型。</p>
<h2>单管独立散热示例</h2><p>环境 40 °C，整周期沟道 RMS 8 A，额外片内损耗 1 W，RθCS 0.3 K/W，RθSA 4 K/W。RθJC 优先取手册 Max，缺失时用 Typ。取默认温度曲线，IRF3205PbF 仅有 Max 电阻基准。各器件栅压和测试电流不同，结果不用于排名。</p>
<table><tr><th>器件</th><th>R25 mΩ</th><th>热态 mΩ</th><th>25 °C 导通 W</th><th>热态导通 W</th><th>Tj °C</th><th>余量 °C</th><th>步数</th></tr>{rows}</table>
<details><summary>全部热模型对照 · ambient 为环境温度，case 固定壳温 70 °C，fixed 指定结温 125 °C</summary><table><tr><th>器件</th><th>曲线</th><th>R25</th><th>模式</th><th>网页 °C</th><th>复算 °C</th><th>mΩ</th><th>导通 W</th></tr>{details}</table></details>
<h2>对称半桥示例</h2><p>每侧一只管，节点附加电容 30 pF，起始换流电流 2 A，斜率 0，设定死区 150 ns，扣除 20 ns。有效窗口 130 ns，对应可用电荷 260 nC。<strong>仅区间电荷的行，电荷、电流和死区均为下限</strong>。最短设定死区包含扣减。只做电荷筛选，不能用于确认实际 ZVS。</p>
<table><tr><th>器件</th><th>母线 V</th><th>来源</th><th>节点 nC</th><th>最小 A</th><th>最短设定 ns</th><th>初筛</th></tr>{zr}</table>
<details><summary>全部电荷对照 · strict 保留原范围，known 给缺失段补入测试值 12 nC，estimate 采用首点电容</summary><table><tr><th>器件</th><th>来源</th><th>策略</th><th>A/μs</th><th>并联</th><th>nC</th><th>最小 A</th><th>复算 ns</th><th>网页 ns</th></tr>{charge_detail}</table></details>
<h2>边界测试</h2><p>覆盖空输入、越温、温度和电压越界、合成慢收敛案例、零可用死区、非整数并联数、反向电流、电流过零、零电流与手动总电荷。稳态模型忽略热耦合与瞬态热阻抗。换流模型忽略谐振能量限制、器件离散性和开关时序变化。</p>
<p><a href="曲线验证报告.html">曲线验证与原图</a>　<a href="使用说明.html">使用说明</a></p>"""
Path('热设计与ZVS验证报告.html').write_text(html,encoding='utf8')

