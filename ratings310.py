"""Read the ratings table independently of cached parameter records."""
import re
from parser import pdf,lock,rows

def ratings(path,items):
 out={'IDM':[],'ID':[]}
 def add(k,v,p,line,cond='',multi=False):
  if not v or abs(float(v))>10000:return
  q=dict(value=float(v),p=p,text=line,condition=cond,multi=multi)
  if q not in out[k]:out[k].append(q)
 def parse(k,tail,line,cond=''):
  tail=re.sub(r'\(\d\)','',tail).replace('−','-').replace('–','-')
  vals=re.findall(r'(?<![\w.])[-+]?\d+(?:\.\d+)?',tail)
  if vals:
   for v in dict.fromkeys(vals):add(k,v,p,line,cond,len(set(vals))>1)
 with lock,pdf.open(path) as doc:
  for i in range(min(4,len(doc))):
   p=i+1
   lines=rows([(x,(y+y1)/2,w) for x,y,x1,y1,w,*_ in doc[i].get_text('words')])
   for j,line in enumerate(lines):
    s=re.sub('[\ue000-\uf8ff]','',line).strip().replace('˚','°')
    if '...' in s or 'revision history' in s.lower():continue
    if not re.search(r'drain|ID,pulse',s,re.I):continue
    prev=lines[j-1] if j else ''
    nxt=lines[j+1] if j+1<len(lines) else ''
    pulse=re.search(r'(?:\bIDM\b.*?(?:pulsed drain|peak drain|drain current \(?pulsed\)?)|\bPulsed drain\b|\bPeak drain current\b|^ID,pulse\b)',s,re.I)
    if pulse and 'reverse' not in s.lower():
     part=s[pulse.start():]
     if re.search(r'drain current \(pulsed\)',part,re.I):
      parse('IDM',re.split(r'\(pulsed\)',part,flags=re.I)[1],part)
     else:
      m=re.search(r'([-−–]?\d+(?:\.\d+)?)\s*(?:A\b|$)',part)
      if m:
       cond=next((v[v.lower().index('pulse duration'):] for v in lines if 'pulse duration' in v.lower() and 'duty' in v.lower()),'')
       if not cond:
        t=re.search(r't\s*=\s*\d+\s*[µμu]s|T[AC]\s*=\s*\d+\s*°C|limited by Tjmax',part,re.I)
        cond=t[0] if t else ''
       parse('IDM',m[1],part,cond)
    if re.search(r'drain current \(continuo|continuous (?:DC )?drain\b|^ID @ TC',s,re.I):
     if 'source-drain' in s.lower():continue
     m=re.search(r'\bT\s*([AC])\s*=\s*(25|100|70)\s*°C',s,re.I)
     cond='T'+m[1].upper()+' = '+m[2]+' °C' if m else ''
     if '(package' in s.lower() or 'wire bond limited' in s.lower():cond='封装限制'
     if '(silicon' in s.lower() or 'silicon limited' in s.lower():cond='芯片限制'
     if 'drain current (continuo' in s.lower() and m:
      parse('ID',s[m.end():],s,cond);continue
     if re.search(r'continuous (?:DC )?drain',s,re.I):
      for v in lines[max(0,j-3):j]:
       val=re.search(r'TC\s*=\s*25\s*°C\s+([-−–]?\d+(?:\.\d+)?)',v,re.I)
       if val:parse('ID',val[1],v+' · '+s,'TC = 25 °C')
      val=re.search(r'(\d+(?:\.\d+)?)\s+(?:V\s*GS\s*=.*)?T\s*C\s*=\s*25\s*°C',prev,re.I)
      if val:parse('ID',val[1],prev+' · '+s,'TC = 25 °C')
     if s.endswith('TA =') and nxt.startswith('ID '):
      s+=' '+nxt;cond='TA · 参见脚注'
     val=re.search(r'([-−–]?\d+(?:\.\d+)?)\s*A?\s*$',s)
     if val and (cond or 'Continuous Drain Current' in s):
      parse('ID',val[1],s,cond or '参见脚注')
 for k,values in out.items():
  for v in items:
   if v['k']!=k or v['vals'][2] is None:continue
   if (v.get('original') or v.get('manual')) or not values:
    values.append(dict(value=v['vals'][2],p=v['p'],text=v['c'],condition='人工修订' if (v.get('original') or v.get('manual')) else '原表记录',multi=False))
  if k=='IDM':
   for v in values:
    if not v['condition']:v['condition']='脉冲条件见原表'
  values.sort(key=lambda v:0 if v['condition']=='人工修订' else 1 if v['multi'] else 2 if v['condition']=='封装限制' else 3 if '25' in v['condition'] or 'pulse duration' in v['condition'].lower() else 6 if v['condition']=='芯片限制' else 5)
  if k=='ID' and values and values[0]['condition']=='封装限制':
   candidates=[v for v in values if v['condition'] in ('封装限制','芯片限制')]
   best=min(candidates,key=lambda v:abs(v['value']))
   values.remove(best);values.insert(0,best)
 return out
