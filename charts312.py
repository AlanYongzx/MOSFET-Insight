"""V3.12. Plot geometry in PDF points is preserved independently of axis values."""
import math, json, re, csv, io, hashlib, logging
from pathlib import Path
from flask import request,send_file
from parser import pdf,lock
import numpy as np

def engine_stamp():
 h=hashlib.sha256()
 for name in ['charts312','panels312','trace312','engine38','raster32']:
  h.update(Path(__file__).with_name(name+'.py').read_bytes())
 return h.hexdigest()[:16]

def dump(a):
 return json.dumps(a,allow_nan=False,ensure_ascii=False,default=lambda v:v.tolist(),separators=(',',':'))

def numbers(row,n):
 return isinstance(row,(list,tuple)) and len(row)==n and all(type(x) in (float,int) and math.isfinite(x) and abs(x)<1e30 for x in row)

def calibrated(q):
 a=q.get('axes')
 if not numbers(a,4) or q.get('logs','') not in ('','x','y','xy'):return False
 return all(a[i]<a[i+1] and (axis not in q.get('logs','') or a[i]>0) for i,axis in [(0,'x'),(2,'y')])

def physical(q,curve):
 if not calibrated(q):raise ValueError('请核对坐标范围与对数轴')
 l,t,r,b=q['box']
 xy=np.asarray(curve['xy'],float)
 result=[]
 for i,axis,f in [(0,'x',(xy[:,0]-l)/(r-l)),(2,'y',(b-xy[:,1])/(b-t))]:
  lo,hi=q['axes'][i:i+2]
  f=np.clip(f,0,1)
  result.append(np.exp(np.log(lo)+(np.log(hi)-np.log(lo))*f) if axis in q['logs'] else lo+(hi-lo)*f)
 return np.column_stack(result)

def retrace(pg,p):
 from trace312 import trace
 p['lines']=trace(pg,p)
 if not p['lines']:p['issues'].append('没有可分离的轨迹，可修正图框或手动描点')
 return p

def extract312(doc):
 from panels312 import panels
 result={'sizes':[[pg.rect.width,pg.rect.height] for pg in doc],'panels':[],'errors':[]}
 try:found=panels(doc)
 except Exception as e:
  logging.exception('panel detection')
  result['errors'].append('图表搜索未完成，可手动框选 · '+type(e).__name__)
  found=[]
 for idx,p in enumerate(found):
  try:
   p=json.loads(dump(p))
   p.update(id=f"p{p['p']}-{idx+1}",saved=False,lines=[])
   for k,v in [('condition',''),('issues',[]),('ticks',{'x':[],'y':[]}),('logs',''),('axes',[None]*4),('xunit',''),('yunit',''),('source','自动识别')]:
    p.setdefault(k,v)
   if not calibrated(p):p['issues'].append('坐标范围待标定')
   if p['kind']!='other':
    retrace(doc[p['p']-1],p)
   else:p['issues'].append('待确认图表类型，可按框重新提取')
   result['panels'].append(json.loads(dump(p)))
  except Exception as e:
   logging.exception('trace %s',idx)
   result['errors'].append('P.'+str(p.get('p','?'))+' 追踪未完成，可重新框选 · '+type(e).__name__)
   p.update(lines=[])
   if 'id' in p:result['panels'].append(p)
 return result

def clean_panel(q,sizes,save):
 if not isinstance(q,dict) or not re.fullmatch(r'[\w-]{1,80}',str(q.get('id',''))):raise ValueError('图表标识无效')
 p=q.get('p')
 if type(p)!=int or not 1<=p<=len(sizes):raise ValueError('请核对页码')
 W,H=sizes[p-1]
 if not numbers(q.get('box'),4):raise ValueError('请框选绘图区')
 l,t,r,b=q['box']
 if not(0<=l<r<=W and 0<=t<b<=H and r-l>=5 and b-t>=5):raise ValueError('图框越界或过小，请在本页内重新框选')
 if save and not calibrated(q):raise ValueError('坐标必须递增，对数轴起点必须大于零')
 if q.get('logs','') not in ('','x','y','xy'):raise ValueError('坐标类型无效')
 for k in ['title','condition','xunit','yunit','kind','source','fig']:
  q[k]=str(q.get(k,''))[:320]
 if not isinstance(q.get('issues'),list):q['issues']=[]
 if save:
  lines=q.get('lines')
  if not isinstance(lines,list) or not 1<=len(lines)<=60:raise ValueError('请保留 1 至 60 条曲线再保存')
  for i,s in enumerate(lines):
   if not isinstance(s,dict) or not isinstance(s.get('xy'),list) or not 2<=len(s['xy'])<=20000:raise ValueError('每条线需要 2 至 20000 个点')
   if any(not numbers(a,2) or not (l-1<=a[0]<=r+1 and t-1<=a[1]<=b+1) for a in s['xy']):raise ValueError('第 '+str(i+1)+' 条曲线超出图框，请先修正或重新提取')
   if len({a[0] for a in s['xy']})<2:raise ValueError('需要至少两个不同横坐标')
   for k in ['label','condition','method']:s[k]=str(s.get(k,''))[:320]
  if len(dump(q))>6000000:raise ValueError('记录过大，请减少采样点')
 return q

def export(q):
 buf=io.StringIO(newline='')
 w=csv.writer(buf)
 def safe(v):
  return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v
 w.writerow(['page','figure','title','kind','condition','line','label','line_condition','method','x','xunit','y','yunit','pdf_x','pdf_y','log_axes'])
 for j,line in enumerate(q['lines']):
  for xy,(x,y) in zip(line['xy'],physical(q,line)):
   w.writerow(map(safe,[q['p'],q['fig'],q['title'],q['kind'],q['condition'],j+1,line['label'],line['condition'],line['method'],format(x,'.12g'),q['xunit'],format(y,'.12g'),q['yunit'],*xy,q['logs']]))
 return buf.getvalue().encode('utf-8-sig')

def supplement(data,legacy):
 # Project the previous extractor's original measured traces into PDF space.
 # Derived integrals and manually saved curves never count as a second observation.
 kinds={'RDS(on)':'rds','Coss':'capacitance','Qoss':'qoss','Eoss':'eoss'}
 panels=data['panels']
 for idx,v in enumerate(legacy.get('series',[])+legacy.get('suggestions',[])):
  if 'base'in v or v.get('custom') or v['k'] not in kinds:continue
  kind=kinds[v['k']];l,t,r,b=v['box'];a,z,m,n=v['axes'];pg=v['p']
  if not calibrated(v) or not (0<=l<r and 0<=t<b):continue
  same=next((p for p in panels if p['p']==pg and all(abs(x-y)<.09*w for x,y,w in zip(p['box'],v['box'],[r-l,b-t,r-l,b-t]))),None)
  if same and same['kind']==kind and calibrated(same) and any(c['label'].lower()==v['k'].lower() for c in same['lines']):continue
  def frac(vals,start,end,axis):
   if axis in v['logs']:return (np.log(np.maximum(vals,start))-math.log(start))/(math.log(end)-math.log(start))
   return (vals-start)/(end-start)
  x,y=np.array(v['points']).T
  xy=np.c_[l+(r-l)*frac(x,a,z,'x'),b-(b-t)*frac(y,m,n,'y')]
  xy=xy[(xy[:,0]>=l-.5)&(xy[:,0]<=r+.5)&(xy[:,1]>=t-.5)&(xy[:,1]<=b+.5)]
  if len(xy)<2:continue
  note=v.get('note','')
  line=dict(xy=xy.round(5).tolist(),label=v['k'],condition=note,issues=['请与原图及测试条件核对'],confidence=.6,method=v['method'])
  q=dict(id='alt-'+str(idx),p=pg,fig=v.get('fig',''),kind=kind,axes=v['axes'],box=v['box'],logs=v['logs'],condition=note,
    title=v['k']+' · 补充候选',saved=False,ticks={'x':[],'y':[]},issues=['补充轨迹，量程来自原提取结果，不含独立刻度证据'],source=v['method'],xunit='°C' if kind=='rds' else 'V',yunit=v['unit'],lines=[line])
  if same and not same['lines'] and same['kind'] in (kind,'other'):
   q.update(id=same['id'],fig=same['fig'] or q['fig'],title=same['title'] or q['title'])
   same.update(q)
  else:panels.append(q)
 panels.sort(key=lambda q:(q['p'],q['box'][1]//10,q['box'][0]))
 return data

def install(app,root,db,get,library_lock):
 @app.get('/page312/<key>/<int:p>')
 def image(key,p):
  with lock:
   get(key)
   with pdf.open(root/(key+'.pdf')) as doc:
    if not 1<=p<=len(doc):return {'error':'页码无效'},400
    pg=doc[p-1];scale=min(3,3600/max(pg.rect.width,pg.rect.height))
    raw=pg.get_pixmap(matrix=pdf.Matrix(scale,scale)).tobytes('png')
  return send_file(io.BytesIO(raw),mimetype='image/png')
 @app.get('/charts312/<key>/<pid>.csv')
 def download(key,pid):
  with db() as c:
   row=c.execute('select payload from charts312 where id=?',(key,)).fetchone()
   panel=json.loads(row[0])['saved'].get(pid) if row else None
  if not panel:return {'error':'请先保存图表'},404
  return send_file(io.BytesIO(export(panel)),mimetype='text/csv',as_attachment=True,download_name='chart-'+pid+'.csv')
 @app.route('/charts312/<key>',methods=['GET','POST'])
 def charts(key):
  with library_lock,db() as c:
   d=get(key);path=root/(key+'.pdf')
   row=c.execute('select revision,payload from charts312 where id=?',(key,)).fetchone()
   rev,data=(row[0],json.loads(row[1])) if row else (0,{'saved':{}})
   stamp=engine_stamp()
   if data.get('engine')!=stamp or data.get('docVersion')!=d['version']:
    with lock,pdf.open(path) as doc:new=extract312(doc)
    try:
     cached=c.execute('select payload from curves where id=?',(key,)).fetchone()
     legacy=json.loads(cached[0]) if cached else None
     if not legacy or legacy.get('sicVersion')!=9:
      from curves import extract
      legacy=extract(path,d['name'],d['items'])
      c.execute('insert or replace into curves values (?,?)',(key,dump(legacy)))
     supplement(new,legacy)
    except Exception:
     app.logger.exception('supplement')
     new['errors'].append('部分补充候选不可用，可继续标定')
    data.update(new,engine=stamp,docVersion=d["version"])
    if row:rev+=1
    c.execute('insert or replace into charts312 values(?,?,?)',(key,rev,dump(data)))
   auto={p['id']:p for p in data['panels']}
   saved=data['saved']
   if request.method=='GET':
    return dict(panels=list({**auto,**saved}.values()),sizes=data['sizes'],errors=data['errors'],version=d['version'],revision=rev)
   o=request.get_json()
   if not isinstance(o,dict) or o.get('version')!=d['version'] or o.get('revision')!=rev:return {'error':'图表已变更，请刷新后重试'},409
   try:
    action=o.get('action')
    q=o.get('panel')
    if not isinstance(q,dict):raise ValueError('缺少图表')
    pid=q.get('id')
    if not isinstance(pid,str) or (pid not in auto and pid not in saved and not pid.startswith('manual-')):raise ValueError('图表已失效')
    if action=='reset':
     saved.pop(pid,None);q=auto.get(pid)
    else:
     q=clean_panel(q,data['sizes'],action=='save')
     if action in ('trace','calibrate'):
      q.update(issues=[],saved=False)
      with lock,pdf.open(path) as doc:
       if action=='trace':retrace(doc[q['p']-1],q)
       else:
        from panels312 import recalibrate
        fields=recalibrate(doc[q['p']-1],q['box'])
        if not fields:raise ValueError('未能标定，保留原结果，请手动填写范围')
        for name in ['ticks','source','issues']:q[name]=fields.get(name,q.get(name))
        for j,axis in [(0,'x'),(2,'y')]:
         pair=fields['axes'][j:j+2]
         if numbers(pair,2):
          q['axes'][j:j+2]=pair
          q['logs']=''.join(k for k in 'xy' if k in (fields['logs'] if k==axis else q.get('logs','')))
         else:q['issues'].append(axis.upper()+' 轴未读出，已保留原范围，请手动核对')
      return dict(panel=json.loads(dump(q)),revision=rev)
     if action!='save':raise ValueError('请选择图表操作')
     q['saved']=True;saved[pid]=q
    rev+=1
    c.execute('update charts312 set revision=?,payload=? where id=?',(rev,dump(data),key))
    return dict(panel=q,revision=rev)
   except (ValueError,TypeError,KeyError,IndexError,ArithmeticError) as e:
    return {'error':str(e) or '请核对图框及坐标'},422
   except Exception:
    app.logger.exception('manual plot extraction')
    return {'error':'提取未完成，可保留现有点并手动修改'},422

