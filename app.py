from flask import Flask,request,send_file,abort,jsonify
from pathlib import Path
import sqlite3,json,io,math,html,os,hashlib
import xlsxwriter,threading
from curves import extract
library_lock=threading.RLock()
from parser import parse,pdf,lock
from waitress import serve

app=Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=40*1024**2,TRUSTED_HOSTS=['127.0.0.1','localhost'])
root=Path(os.environ.get('MOS_DATA',Path(__file__).parent/'data'))
root.mkdir(exist_ok=True)
def db():return sqlite3.connect(root/'devices.sqlite',timeout=12)
with db() as c:
 c.execute('create table if not exists curves(id text primary key, payload text)')
 c.execute('create table if not exists docs(id text primary key, payload text, version integer default 1)')
def get(key):
 with db() as c:r=c.execute('select payload,version from docs where id=?',(key,)).fetchone()
 if not r:abort(404)
 return dict(json.loads(r[0]),version=r[1])
def ingest(b):
 with library_lock:return ingest_locked(b)
def ingest_locked(b):
 key=hashlib.sha256(b).hexdigest()
 with db() as c:
  if c.execute('select 1 from docs where id=?',(key,)).fetchone():return get(key),True
  d=parse(b)
  (root/(key+'.pdf')).write_bytes(b)
  c.execute('insert or ignore into docs(id,payload) values (?,?)',(key,json.dumps(d)))
 return get(key),False
@app.before_request
def guard():
 if request.method=='POST' and (request.headers.get('X-Insight')!='1' or request.headers.get('Sec-Fetch-Site')=='cross-site'):abort(403)
@app.after_request
def protect(r):
 r.headers['X-Content-Type-Options']='nosniff'
 r.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
 r.headers['Cache-Control']='no-store'
 return r
@app.get('/')
def home():return app.send_static_file('index.html')
@app.get('/api')
def library():
 with db() as c:return jsonify([dict(json.loads(s),version=n) for s,n in c.execute('select payload,version from docs order by rowid')])
@app.post('/api')
def upload():
 b=request.files['file'].read()
 if not b.startswith(b'%PDF'):return {'error':'文件不是有效 PDF'},400
 try:
  d,old=ingest(b)
  return {'device':d,'duplicate':old}
 except ValueError as e:return {'error':str(e)},422
 except (RuntimeError,IndexError,pdf.FileDataError):return {'error':'PDF 损坏或版式不支持'},422
@app.post('/api/<key>/<int:n>')
def change(key,n):
 d=get(key);r=request.json
 if n>=len(d['items']):abort(404)
 item=d['items'][n]
 if r.get('restore'):
  if 'original' in item:item.update(item.pop('original'))
 else:
  vs=r.get('vals');note=r.get('c')
  if not isinstance(note,str) or len(note)>2000 or not isinstance(vs,list) or len(vs)!=3:abort(400)
  ns=[v for v in vs if v is not None]
  if not ns or any(type(v) not in (int,float) or not abs(v)<1e12 for v in ns) or ns!=sorted(ns):return {'error':'请检查数值及 Min ≤ Typ ≤ Max'},400
  if item['k'] in ('RDS(on)','Qg','VDSS') and min(ns)<=0:return {'error':'此参数必须大于零'},400
  item.setdefault('original',dict(c=item['c'],vals=item['vals']))
  item.update(vals=vs,c=note)
 with db() as c:
  if not c.execute('update docs set payload=?, version=version+1 where id=? and version=?',(json.dumps(d),key,r.get('version'))).rowcount:return {'error':'数据已更新，请刷新页面'},409
 return get(key)
@app.get('/curves/<key>')
def curves(key):
 with library_lock,db() as c:
  d=get(key)
  r=c.execute('select payload from curves where id=?',(key,)).fetchone()
  if r:return json.loads(r[0])
  data=extract(root/(key+'.pdf'),d['name'])
  c.execute('insert or replace into curves values (?,?)',(key,json.dumps(data,allow_nan=False)))
  return data

@app.post('/api/<key>/remove')
def remove(key):
 with library_lock,lock,db() as c:
  d=get(key)
  if request.json.get('version')!=d['version']:return {'error':'记录已变更，请刷新后重试'},409
  path=root/(key+'.pdf')
  c.execute('pragma secure_delete=ON')
  if not c.execute('delete from docs where id=? and version=?',(key,d['version'])).rowcount:abort(409)
  c.execute('delete from curves where id=?',(key,))
  try:
   backup=path.read_bytes() if path.exists() else None
   path.unlink(missing_ok=True)
  except OSError:
   c.rollback()
   return {'error':'PDF 副本正被使用，请关闭文件后重试'},409
  try:c.commit()
  except sqlite3.Error:
   if backup is not None:path.write_bytes(backup)
   raise
 return {'removed':key}

@app.get('/doc/<key>/<int:p>')
def source(key,p):
 d=get(key);path=root/(key+'.pdf')
 if not p:return send_file(path,download_name=d['name']+'.pdf',as_attachment=True)
 if p>d['pages']:abort(404)
 with lock,pdf.open(path) as f:
  page=f[p-1]
  img=page.get_pixmap(matrix=pdf.Matrix(*(2*[min(2.4,2600/max(page.rect))]))).tobytes()
 return app.response_class(img,mimetype='image/png')
@app.get('/export/<key>/<fmt>')
def export(key,fmt):
 d=get(key)
 rows=[['参数组','参数','名称','Min','Typ','Max','单位','条件摘录','PDF 页','来源','原始值 / 条件']]
 for i in d['items']:
  rows.append([i['group'],i['k'],i['label'],*i['vals'],i['u'],i['c'],i['p'],'人工修订' if 'original' in i else '自动提取',json.dumps(i.get('original',''),ensure_ascii=False) if 'original' in i else ''])
 meta=f"{d['name']}  ·  {d['brand']}  ·  {d['pkg']}  ·  Rev {d['rev']}"
 warning='仅用于初筛，请核对原表、共享测试条件与脚注。空白代表未提取或未列出。'
 if fmt=='json':b=json.dumps(d,ensure_ascii=False,indent=2).encode()
 elif fmt=='html':
  table=''.join('<tr>'+''.join('<td>'+html.escape(str(v if v!=None else ''))+'</td>' for v in row)+'</tr>' for row in rows)
  b=f'<!doctype html><meta charset=utf-8><title>{html.escape(meta)}</title><style>body{{font:14px/1.6 system-ui;margin:4%}}td{{padding:8px;border-bottom:1px solid #ccc}}tr:first-child{{background:#113643;color:white}}table{{border-collapse:collapse}}</style><h1>{html.escape(meta)}</h1>{warning}<table>{table}</table>SHA256 {key}'.encode()
 elif fmt=='xlsx':
  f=io.BytesIO()
  with xlsxwriter.Workbook(f,{'strings_to_formulas':False,'strings_to_urls':False}) as wb:
   sh=wb.add_worksheet('器件参数');hdr=wb.add_format(dict(bg_color='#104541',font_color='white',bold=True))
   sh.merge_range(0,0,0,10,meta,hdr);sh.merge_range(1,0,1,10,warning);sh.merge_range(2,0,2,10,'SHA256 '+key)
   for j,w in enumerate([16,16,24,11,11,11,10,80,11,15,65]):sh.set_column(j,j,w)
   for j,row in enumerate(rows):sh.write_row(j+3,0,row,None if j else hdr)
   sh.freeze_panes(4,2);sh.autofilter(3,0,2+len(rows),10)
  b=f.getvalue()
 else:abort(404)
 return send_file(io.BytesIO(b),download_name=d['name']+'.'+fmt,as_attachment=True)
if __name__=='__main__':serve(app,host='127.0.0.1',port=int(os.environ.get('MOS_PORT','8000')),threads=4,max_request_body_size=42*1024**2)

