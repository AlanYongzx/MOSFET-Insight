"""Text-layer fallback. Locate value columns by header centres, never by part number."""
import re
from collections import Counter

def identity(txt,old,brand):
 upper=txt.upper()
 if 'VISHAY' in upper:brand='Vishay'
 elif 'TEXAS INSTRUMENTS' in upper or 'TI.COM' in upper or 'NEXFET' in upper:brand='TI'
 elif 'STMICROELECTRONICS' in upper or 'ST.COM' in upper or 'MDMESH' in upper:brand='ST'
 elif any(k in upper for k in ('INFINEON','COOLMOS','OPTIMOS','COOLSIC')):brand='Infineon'
 pat={'TI':r'CSD\d{5}[A-Z0-9]+','ST':r'ST[A-Z]{1,5}\d[A-Z0-9-]{3,}','Vishay':r'(?:SI[A-Z]{1,5}|IRF[A-Z]*)\d[A-Z0-9-]{1,}','Infineon':r'(?:IP|IM|IA|BS)[A-Z]{1,5}\d[A-Z0-9-]{3,}'}.get(brand)
 models=[]
 if pat:
  models=[m for m in re.findall(r'\b'+pat+r'\b',upper) if not m.endswith(('PBF','TRPBF'))]
  if models:old=Counter(models).most_common(1)[0][0]
 return old,brand,list(dict.fromkeys([old,*models]))[:30]

def supplement(pg,out,existing):
 from parser import clean,norm,spec,cond,rows,aliases
 w=[((l+r)/2,(t+b)/2,clean(s)) for l,t,r,b,s,*_ in pg.get_text('words') if clean(s)]
 h=pg.rect.height
 def emit(k,vals,note,y,source):
  if k in existing or not any(a is not None for a in vals):return
  nums=[a for a in vals if a is not None]
  if sorted(nums)!=nums or (k!="VDSS" and (min(nums)<0 or max(nums)<=0)):return
  g,label,u=spec[k]
  rec=dict(k=k,label=label,group=g,u=u,vals=vals,c=cond(note),p=pg.number+1,
           box=[max(0,(y-8)*100/h),min(100,(y+8)*100/h)],method=source)
  if not any(r['k']==k and r['vals']==vals and r['c']==rec['c'] for r in out):out.append(rec)
 lookup={**aliases,'bvdss':'VDSS','vdsbr':'VDSS','vds':'VDSS','vbrds':'VDSS'}
 wanted={'VDSS','RDS(on)','VGS(th)','Qg','Qgs','Qgd','Ciss','Crss','Coss','Qoss','Eoss','Qrr','trr','gfs','RG','VSD','td(on)','td(off)','tr','tf'}
 headers=[]
 for x,y,s in w:
  if norm(s)!='typ':continue
  near={norm(z):u for u,v,z in w if abs(v-y)<5}
  if not ('min' in near and 'max' in near):continue
  a,b=near['min'],near['max']
  if a<x<b and a>pg.rect.width*.45:headers.append((y,a,x,b,near))
 headers.sort()
 for idx,(top,a,t,b,header) in enumerate(headers):
  stop=headers[idx+1][0] if idx+1<len(headers) else h-25
  dx=min(b-t,t-a)
  left=a-dx*.48;right=b+dx*.50
  if dx<12:continue
  body=[(x,y,s) for x,y,s in w if top+4<y<stop]
  syms=[]
  for x,y,s in body:
   if x>min(a*.63,pg.rect.width*.44):continue
   if 'symbol' in header and abs(x-header['symbol'])>28:continue
   k=lookup.get(norm(s))
   if s in ('V','Q','R','C') and x>150:
    parts=sorted((u,z) for u,v,z in body if x<u<x+36 and abs(v-y)<5)
    if parts:k=lookup.get(norm(s+parts[0][1]))
   if k not in wanted:continue
   if k=='VDSS' and norm(s)=='vds' and not any('breakdown' in z.lower() for u,v,z in body if abs(v-y)<8):continue
   if x>200 and 'symbol' not in header and norm(s) in ('vds','vgs','tr','tf'):continue
   syms.append((y,x,k))
  numbers=[]
  for x,y,s in sorted(body,key=lambda v:v[1]):
   if not left<x<right:continue
   m=re.fullmatch(r'([+-]?\d+(?:\.\d+)?)(?:\(\d+\))?',s)
   if not m:continue
   col=min(range(3),key=lambda j:abs(x-[a,t,b][j]))
   if abs(x-[a,t,b][col])>dx*.46:continue
   if not numbers or y-numbers[-1][0]>3:numbers.append((y,[None]*3))
   numbers[-1][1][col]=float(m[1])
  for y,vals in numbers:
   if not syms:continue
   sy,sx,k=min(syms,key=lambda v:(round(abs(v[0]-y)/3),-v[1]))
   if k in existing or abs(sy-y)>(24 if k=='RDS(on)' else 7):continue
   unit=spec[k][2]
   possible={'mΩ':['Ω','mΩ','mW'],'nC':['nC','μC','pC'],'pF':['pF','nF'],'ns':['ns','μs']}.get(unit,[unit])
   units=sorted((abs(v-y),z) for u,v,z in body if right<u<=right+65 and abs(v-y)<35 and z in possible)
   if k=='RDS(on)' and not units:continue
   if units and units[0][1] in ('Ω','μC','nF','μs') and units[0][1]!=unit:
    vals=[round(a*1000,9) if a is not None else None for a in vals]
   if units and units[0][1]=='pC' and unit=='nC':
    vals=[round(a/1000,12) if a is not None else None for a in vals]
   if k=='VDSS' and not vals[0]:continue
   if k=='RDS(on)' and (not any(vals[1:]) or any(v<=0 for v in vals if v is not None)):continue
   nearby=[(u,v,z) for u,v,z in body if sx+10<u<left and abs(v-y)<5]
   note=' '.join(rows(nearby))
   if k=='RDS(on)' and abs(sy-y)>5:
    if not re.search(r'VGS=-?([1-9]|0[.])',note.replace(' ',''),re.I):continue
   if k=='RDS(on)' and 'VGS' not in note.replace(' ',''):
    note+=' '+' '.join(rows([(u,v,z) for u,v,z in body if sx+10<u<left and y+5<v<y+17 and u>sx+65]))
   if k=='Coss' and 'eq.' in note.lower():continue
   if k in ('Qg','Qgd','Qgs','Coss','Crss','Ciss'):note+=' · 共用条件见原表'
   if k=='RDS(on)' and not re.search(r'T\s*(?:[jJC]|vj)\s*=',note):
    s=' '.join(pg.get_text().split())
    temp=re.search(r'T\s*([ACJj])\s*=\s*25\s*[°º]C',s)
    if temp:note+=' · T'+temp[1]+' = 25 °C (页内条件，需核对)'
   emit(k,vals,note,y,'表头定位')
 # Keep rated voltage distinct from electrical minimum breakdown.
 if 'VDSS' not in existing and not any(r['k']=='VDSS' for r in out):
  for x,y,s in w:
   if norm(s)!='vdss':continue
   line=sorted((u,z) for u,v,z in w if u>x and abs(y-v)<4)
   for (u,z),(_,n) in zip(line,line[1:]):
    if re.fullmatch(r'\d+(?:\.\d+)?',z) and n=='V' and float(z)>=10:
     emit('VDSS',[float(z),None,None],'额定耐压，非击穿实测值 · 见原页',y,'额定值');return

