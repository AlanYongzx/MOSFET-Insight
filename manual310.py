"""Manual entry is independent of page OCR and engineering solvers."""
from parser import pdf,lock,spec
import json

def readable(blob,key,filename):
 with lock,pdf.open(stream=blob,filetype='pdf') as doc:
  if doc.needs_pass or not 1<=len(doc)<=150:raise ValueError('请使用未加密的 1–150 页 PDF')
  if any(max(p.rect)>2200 or p.rect.is_empty for p in doc):raise ValueError('请缩小页面尺寸或拆分 PDF')
  return dict(id=key,name=filename.rsplit('.',1)[0][:80] or 'PDF-'+key[:8],brand='待确认',tech='待确认',pkg='待确认',rev='—',pages=len(doc),items=[],variants=[],manualImport=True)

def saved(c,key):
 data=dict(custom=[],series=[],extra310=[],suggestions=[],estimates=[],errors=[],manualOnly=True)
 for n,cfg,res in c.execute('select n,cfg,result from custom where id=? order by n',(key,)):
  data['custom'].append(dict(n=n,cfg=json.loads(cfg)))
  for s in json.loads(res):data['extra310' if 'xname' in s else 'series'].append(dict(s,custom=n,grade='人工'))
 return data

def update(d,o):
 if not isinstance(o,dict):raise ValueError('请重新填写数据')
 if 'profile' in o:
  for f in ('name','brand','pkg','tech'):
   v=o['profile'][f].strip()
   if not v or len(v)>80 or not v.isprintable() or v[0] in '=+-@':raise ValueError('请填写型号、厂商、封装及材料，未知项填待确认')
   d[f]=v
  return
 i=o.get('index')
 if i is not None and (type(i)!=int or not 0<=i<len(d['items']) or not d['items'][i].get('manual')):raise ValueError('只能操作手动补录的条目')
 if o.get('remove') and i is not None:
  d['items'].pop(i);return
 k=o['k'];p=o['p'];vs=o['vals'];note=o['c'].strip()
 if k not in spec or type(p)!=int or not 1<=p<=d['pages']:raise ValueError('请核对参数和原文页码')
 if not isinstance(vs,list) or len(vs)!=3 or len(note)>2000:raise ValueError('请核对条件和数值')
 nums=[v for v in vs if v is not None]
 if not nums or any(type(v) not in (int,float) or not abs(v)<1e12 for v in nums) or nums!=sorted(nums):raise ValueError('至少填写一个数值，并满足 Min ≤ Typ ≤ Max')
 if k=='VDSS' and not vs[0]:raise ValueError('请在 Min 栏填写带极性的耐压值')
 if k in ('ID','IDM','TJ') and vs[2] is None:raise ValueError('请在 Max 栏填写额定值')
 if k in ('ID','IDM') and not vs[2]:raise ValueError('额定电流不能为零')
 if k in ('Qg','RDS(on)','RθJC','RθJA','RθCS') and min(nums)<=0:raise ValueError('该参数必须大于零')
 group,label,u=spec[k]
 r=dict(k=k,p=p,c=note,vals=vs,group=group,label=label,u=u,manual=True,method='手动补录')
 if i is None:d['items'].append(r)
 else:d['items'][i]=r
