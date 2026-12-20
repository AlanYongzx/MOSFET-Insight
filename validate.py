"""Replay all 8 uploads into an isolated SQLite library and compare against transcribed tables."""
import os,tempfile,io,json,re,html,base64
from pathlib import Path
from openpyxl import load_workbook
from samples import files
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ['MOS_DATA']=tmp.name
from app import app
client=app.test_client()
headers={'X-Insight':'1'}
N=None
# name, voltage, threshold, rows (Rtyp,Rmax,Vgs,Id,T), Qg, Coss, Rjc, source pages
gold=[
('C3M0045065K',650,[(1.8,2.6,3.6),(N,2.2,N)],[(45,60,15,17.6,25),(61,N,15,17.6,175)],(63,N),(101,N),(.85,N),(2,2,2,3)),
('IMZA65R050M2H',650,[(3.5,4.5,5.6)],[(65,N,15,18.2,25),(50,62,18,18.2,25),(46,N,20,18.2,25),(82,N,18,18.2,175)],(22,N),(59,77),(N,.98),(5,6,6,4)),
('IPT012N08N5',80,[(2.2,3,3.8)],[(1,1.2,10,150,25),(1.3,1.7,6,75,25)],(178,223),(2000,2600),(.2,.4),(5,6,5,4)),
('IRF3205PbF',55,[(2,N,4)],[(N,8,10,62,25)],(N,146),(781,N),(N,.75),(2,2,2,1)),
('IRF100P218',100,[(2.2,N,3.8)],[(1.1,1.28,10,100,25),(1.3,1.5,6,50,25)],(330,412),(3500,N),(N,.27),(4,5,4,3)),
('IRF100P219',100,[(2.3,3,3.8)],[(1.4,1.7,10,100,25),(1.7,2.1,6,50,25)],(168,210),(1800,2300),(.3,.44),(5,6,5,4)),
('IRFP4368PbF',75,[(2,N,4)],[(1.46,1.85,10,195,25)],(380,570),(1670,N),(N,.29),(2,2,2,1)),
('IRFP7530PbF',60,[(2.1,N,3.7)],[(1.65,2,10,100,25),(2.1,N,6,50,25)],(274,411),(1266,N),(N,.44),(2,3,3,2))]
assert len(files)==len(gold)
details='';summary='';total=checked=0
for f,(name,v,th,res,q,co,rc,pp) in zip(files,gold):
 def upload():
  return client.post('/api',data={'file':(io.BytesIO(f.read_bytes()),'anonymous.pdf')},headers=headers).get_json()
 d=upload()['device'];key=d['id'];items=d['items']
 print(name,len(items))
 assert d['name']==name and upload()['duplicate']
 def records(k):return [r for r in items if r['k']==k]
 for i,(_,_,vg,amp,t) in enumerate(res):
  z=records('RDS(on)')[i]['c'].upper().replace(' ','').replace('6.0V','6V')
  assert f'VGS={vg}V' in z and f'ID={amp}A' in z and re.search(f'T[JC]={t}°C',z),z
 if name=='IRF3205PbF':
  assert '75 A' in records('ID')[0]['c'] and '破坏' in records('EAS')[0]['c']
 if name.startswith('IRFP'):
  assert all(t in r['c'] for t,r in zip(['25°C','125°C'],records('Qrr')))
 if name=='IPT012N08N5':assert ['TC =25' in records('ID')[0]['c'],'TC =100' in records('ID')[1]['c'],'TA =25' in records('ID')[2]['c']]==[True]*3
 expected={'VDSS':('V',pp[0],[(v,N,N)]),'VGS(th)':('V',pp[0],th),'RDS(on)':('mΩ',pp[0],[(N,x,y) for x,y,*_ in res]),'Qg':('nC',pp[1],[(N,*q)]),'Coss':('pF',pp[2],[(N,*co)]),'RθJC':('°C/W',pp[3],[(N,*rc)])}
 before=checked
 for k,(unit,p,values) in expected.items():
  rr=records(k)
  assert len(rr)==len(values),(name,k,rr)
  for r,vals in zip(rr,values):
   assert (r['u'],r['p'],r['vals'])==(unit,p,list(vals)),(r,vals)
   checked+=1
   details+=f"<tr><td>{name}</td><td>{k}</td><td>{p}</td>"+''.join(f"<td>{x if x!=None else '—'}</td>" for x in vals)+f"<td>{unit}</td><td>{html.escape(r['c'])}</td></tr>"
 for p in set(r['p'] for r in items):assert client.get(f'/doc/{key}/{p}').data.startswith(b'\x89PNG')
 assert all(0<=r['box'][0]<r['box'][1]<=100 for r in items)
 url='/export/'+key+'/'
 assert json.loads(client.get(url+'json').data)['items']==items
 assert client.get(url+'html').data.count(b'<tr>')==len(items)+1
 ws=load_workbook(io.BytesIO(client.get(url+'xlsx').data)).active
 assert ws.max_row==len(items)+4
 for j,r in enumerate(items):assert [ws.cell(j+5,n).value for n in (4,5,6)]==r['vals']
 ix=items.index(records('RDS(on)')[0]);u=f'/api/{key}/{ix}'
 edit=dict(vals=[None,7,9],c='test',version=d['version'])
 assert client.post(u,json=edit,headers=headers).status_code==200
 assert client.post(u,json=edit,headers=headers).status_code==409
 updated=upload()['device']
 assert updated['items'][ix]['vals']==edit['vals']
 assert client.post(u,json=dict(restore=True,version=updated['version']),headers=headers).get_json()['items']==items
 total+=len(items)
 summary+=f'<tr><td>{name}</td><td>{len(items)}</td><td>{checked-before}</td><td>{v} V</td><td>{len(res)}</td><td>通过</td></tr>'
assert len(client.get('/api').get_json())==8
print('PASS',total,checked)
report=f"""<!doctype html><meta charset=utf-8><title>MOSFET Insight · MVP 验证</title>
<style>body{{max-width:1180px;margin:4% auto;padding:0 20px;font:15px/1.7 system-ui;color:#183748}}strong,h2{{color:#007968}}td,th{{text-align:left;padding:9px;border-bottom:1px solid #dfe6ee}}th{{background:#edf6f6}}table{{border-collapse:collapse;width:100%;font-size:14px}}tr:hover{{background:#f6fafb}}img{{max-width:100%}}</style>
<h1>MOSFET Insight　第一版验证报告</h1>
<p>从两处本机目录读取原始 PDF，在临时库中将每份文件以 anonymous.pdf 上传。<strong>8 个型号匹配，{total} 条记录中 {checked} 条与人工整理的核心参数基准一致。</strong>同一参数的不同工况单列。样本也用于开发解析规则，结果不能外推到其他版式。</p>
<table><tr><th>器件</th><th>总记录</th><th>核对行数</th><th>VDSS</th><th>RDS(on) 工况数</th><th>回归测试</th></tr>{summary}</table>
<h2>检查范围</h2><p>逐行比较 VDSS、VGS(th)、RDS(on)、Qg、Coss 和 RθJC 的 Min / Typ / Max（含空值）、标准化单位及 PDF 页码。另核对全部导通电阻的栅压、电流和温度数值，抽查 IPT012N08N5 的 TC / TA、两款 IRFP 的 Qrr 温度及 IRF3205PbF 的限流和破坏值脚注。其余 {total-checked} 条未逐行比对原文，条件列为自动摘录。</p>
<p>逐份测试匿名导入、去重、原页 PNG、坐标范围、保存修订、旧版本冲突、重复上传保留修订、恢复原值。JSON 比对全部记录，HTML 核对行数，Excel 回读三列数值。每次执行 validate.py 都使用独立临时库。</p>
<h2>已核对的核心数值</h2><table><tr><th>型号</th><th>参数</th><th>页</th><th>Min</th><th>Typ</th><th>Max</th><th>单位</th><th>条件摘录</th></tr>{details}</table>
<p>验证的是软件读取与保存行为。原表中的限值、脚注、热边界及实际工况仍需设计人员确认。</p>"""
Path('验证报告.html').write_text(report,encoding='utf8')

