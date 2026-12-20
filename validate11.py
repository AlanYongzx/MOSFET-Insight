"""Curve regression test with reference points read from plots and specification tables."""
from samples import files
from curves import *
from pathlib import Path
import base64,html
# x, y. Approximate chart readings, independently specified in physical coordinates.
refs=[
 [[(25,1),(150,1.23)],[(0,95),(150,74)],[(0,62),(150,64)],[(0,49),(150,58)],[(100,185),(600,101)],[(400,10.3),(600,20.5)]],
 [[(25,1),(150,1.5)],[(100,105),(400,59)],[(200,29),(400,42)],[(400,5.7),(600,11.5)]],
 [[(25,1.2),(150,2.1)],[(25,1),(150,1.75)],[(20,5000),(40,2000)]],
 [[(25,1),(100,1.5)],[(10,1350),(25,781)]],
 [[(25,1),(150,1.7)],[(20,8500),(50,3500)]],
 [[(25,1),(150,1.8)],[(20,4500),(50,1800)]],
 [[(25,1),(100,1.5)],[(10,4000),(50,1670)],[(50,2.15),(70,4.35)]],
 [[(25,1),(100,1.5)],[(1,5000),(25,1266)],[(25,.53),(50,1.55)]]]
def overlay(pg,s):
 l,t,r,b=s['box'];xa,xb,ya,yb=s['axes'];clip=pdf.Rect(l-40,t-15,r+12,b+32)
 def frac(v,a,b,log):return math.log(v/a)/math.log(b/a) if log else (v-a)/(b-a)
 pts=[(l+(r-l)*frac(x,xa,xb,'x' in s['logs']),b-(b-t)*frac(y,ya,yb,'y' in s['logs'])) for x,y in s['points']]
 pic=pg.get_pixmap(matrix=pdf.Matrix(2,2),clip=clip)
 uri=base64.b64encode(pic.tobytes()).decode()
 path=' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
 return f'<svg viewBox="{clip.x0} {clip.y0} {clip.width} {clip.height}"><image x="{clip.x0}" y="{clip.y0}" width="{clip.width}" height="{clip.height}" href="data:image/png;base64,{uri}"/><polyline points="{path}" fill="none" stroke="#e5390e" opacity=".8" stroke-width="1"/></svg>'
assert len(files)==len(refs)==len(profiles)
errors=[];table='';cards='';cnt=0
for name,f,ref in zip(profiles,files,refs):
 data=extract(f,name);a=data['series'];assert len(a)==len(ref)+2 and not data['errors']
 print(name,len(a));cnt+=len(a)
 with pdf.open(f) as doc:
  cards+=f'<h2>{name}</h2><section>'
  for s,pairs in zip(a,ref):
   x,y=np.array(s['points']).T
   assert np.all(np.diff(x)>0)
   title=f"{s['k']} · {s['note']} · P.{s['p']} 图 {s['fig']}"
   cards+=f'<article>{title} {overlay(doc[s["p"]-1],s)}</article>'
   for u,v in pairs:
    assert x[0]<=u<=x[-1]
    actual=np.interp(u,x,y);err=abs(actual/v-1)*100
    errors.append(err)
    table+=f'<tr><td>{name}</td><td>{title}</td><td>{u}</td><td>{v}</td><td>{actual:.4g} {s["unit"]}</td><td>{err:.2f}%</td></tr>'
    if err>5:print('check',name,title,u,v,actual,err)
  cards+='</section>'
 c=next(r for r in a if r['k']==C)
 x,y=np.array(c['points']).T
 for s in a[-2:]:
  xx,yy=np.array(s['points']).T
  assert xx[0]==s['base'] and yy[0]==0 and np.all(np.diff(yy)>=0)
  # Independent numerical quadrature on a fine mesh
  z=np.linspace(x[0],x[-1],50001)
  g=np.interp(z,x,y)
  val=np.trapezoid(g/1000 if s['k']==Q else g*z/1e6,z)
  assert abs(val/yy[-1]-1)<.0001
print(cnt,len(errors),max(errors))
report=f"""<!doctype html><meta charset=utf-8><title>MOSFET Insight V1.1 曲线验证</title>
<style>body{{max-width:1220px;margin:4% auto;padding:0 20px;font:15px/1.7 system-ui;color:#183748}}strong,h2{{color:#007968}}td,th{{text-align:left;padding:8px;border-bottom:1px solid #dfe6ee}}th{{background:#edf6f6}}table{{border-collapse:collapse;width:100%;font-size:14px}}tr:hover{{background:#f6fafb}}section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(345px,1fr));gap:15px}}article{{border:1px solid #dee5ee;padding:12px;border-radius:10px}}svg{{display:block;width:100%}}body:has(input:checked) polyline{{display:none}}</style>
<h1>MOSFET Insight V1.1　曲线验证</h1>
<p>8 份 PDF 共 {cnt} 条序列，包括 12 条导通电阻温度曲线、8 条输出电容曲线、1 条输出电荷原图、4 条储能原图，以及 16 条积分序列。图框与坐标轴按本地手册校准，程序从 PDF 路径或渲染像素获取数据。多曲线图只覆盖已选系列。</p>
<p><strong>{len(errors)} 个抽查点，最大相对偏差 {max(errors):.2f}%</strong>。每条直接提取曲线取两点，对照原图目读近似值或手册参数，部分参考点与调试样本重合。抽查仅检查数量级与曲线匹配，不代表全曲线误差、硬件实测或独立泛化测试。温度轴单位 °C，其他横轴为 V。图例区域用插值，可能损失局部细节。</p>
<p>16 条积分序列用独立的 50001 点梯形积分复核末值，偏差均小于 0.01%。这只验证算法，不能消除 Coss 读图误差。积分从提取到的第一个电压开始。非零起点仅为增量，不对缺失段外推。原始储能与积分估算可能不同。</p>
<details open><summary>展开或收起抽查明细</summary><table><tr><th>器件</th><th>手册曲线</th><th>横坐标</th><th>参考</th><th>提取</th><th>相对偏差</th></tr>{table}</table></details>
<h1>原图与提取线</h1><label><input type=checkbox> 隐藏橙色提取线</label>{cards}"""
Path('曲线验证报告.html').write_text(report,encoding='utf8')
assert max(errors)<=5

