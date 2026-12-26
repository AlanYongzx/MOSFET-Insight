import re, hashlib, threading
from collections import Counter
import pymupdf as pdf
lock=threading.Lock()
groups={
'静态特性':'VDSS:耐压:V RDS(on):导通电阻:mΩ VGS(th):阈值电压:V gfs:跨导:S IDSS:漏极漏电流:μA IGSS:栅极漏电流:nA',
'驱动与电荷':'Qg:总栅极电荷:nC Qgs:栅源电荷:nC Qgd:米勒电荷:nC Qsw:开关电荷:nC Vplateau:米勒平台:V RG:内部栅阻:Ω VGS(on):推荐开通:V VGS(off):推荐关断:V',
'动态特性':'Ciss:输入电容:pF Coss:输出电容:pF Crss:反向传输电容:pF Co(er):能量等效电容:pF Co(tr):时间等效电容:pF Qoss:输出电荷:nC Eoss:输出储能:μJ Eon:开通能量:μJ Eoff:关断能量:μJ td(on):开通延迟:ns td(off):关断延迟:ns tr:上升时间:ns tf:下降时间:ns',
'反向导通':'tfr:正向恢复时间:ns Qfr:正向恢复电荷:nC VSD:反向压降:V trr:反向恢复时间:ns Qrr:反向恢复电荷:nC Irrm:反向恢复峰值:A IS:持续反向电流:A ISM:脉冲反向电流:A',
'额定与热':'ID:连续漏极电流:A IDM:脉冲漏极电流:A VGS:栅压限值:V TJ:结温:°C PD:耗散功率:W RθJC:结壳热阻:°C/W RθJA:结环热阻:°C/W RθCS:壳至散热器热阻:°C/W EAS:单脉冲雪崩能量:mJ EAR:重复雪崩能量:mJ IAS:雪崩电流:A'}
spec={k:(g,l,u) for g,items in groups.items() for k,l,u in (i.split(':') for i in items.split())}
def norm(s):return re.sub('[^a-z0-9]','',s.lower().replace('θ','th'))
aliases={norm(k):k for k in spec}
aliases.update(vbrdss='VDSS',rgint='RG',isdc='IS',iddc='ID',idpulse='IDM',ispulse='ISM',ptot='PD',tjtstg='TJ',cosseffer='Co(er)',cossefftr='Co(tr)',cossEr='Co(er)',vgspl='Vplateau')
def clean(s):
 return re.sub('[\ue000-\uf8ff]','',s.translate(str.maketrans('Ω‑−˚µ\x03','ΩθΩ--°μ '))).strip()
def rows(words):
 a=[]
 for x,y,s in sorted(words,key=lambda w:w[1]):
  if not a or y-a[-1][0]>5:a.append((y,[]))
  a[-1][1].append((x,s))
 return [' '.join(s for _,s in sorted(line)) for _,line in a]
def cond(s):
 if re.search(r'T =.*R =.*A [tT][hH]JA',s):
  s=re.sub(r' (?:GS )?A [tT][hH]JA','',s).replace('V =','VGS =').replace('T =','TA =').replace('R =','RθJA =')
 s=s.replace(' VF =',' V · F =').replace('ºC','°C').replace('d i F /d t','diF/dt')
 return re.sub(r'\b([VIRT]) (GS|DS|DD|D|C|j|J|F|G|R|SD|S)\b',r'\1\2',s).strip(' -·').replace(' VF =',' V · F =')
def number(s):
 if re.fullmatch(r'[+-]?\d+(?:\.\d+)?',s):return float(s)
def parse(blob,filename=""):
 with lock,pdf.open(stream=blob,filetype='pdf') as d:
  if d.needs_pass or not 1<=len(d)<=150:raise ValueError('请使用未加密的 1–150 页 PDF')
  head=clean(d[0].get_text())
  txt=head+' '+clean(d[min(1,len(d)-1)].get_text())
  models=re.findall(r'\b(?:IRF[A-Z]*|IP[A-Z]{1,4}|IM[A-Z]{1,4}|C[23]M|ST[A-Z]{1,5}|BS[ACZ]|SCT|FD[A-Z]+|AO|NVM|TK|IX[A-Z]+)\d[A-Za-z0-9\-]{3,}(?:PbF)?\b',txt)
  if not models:models=['PDF-'+hashlib.sha256(blob).hexdigest()[:8]]
  name=Counter(models).most_common(1)[0][0]
  pkg=re.search(r'(?:PG-)?TO[ -]?\d{3}(?:AC|-\d)?|TOLL',head)
  rev=re.search(r'Rev(?:ision|\.)?\s*([\d.]+)',head)
  brand='Infineon' if re.search('infineon|英飞凌|IRF|OptiMOS|CoolSiC',txt,re.I) else 'Cree / Wolfspeed' if re.search('C3M|Wolfspeed|Cree',txt,re.I) else '待确认'
  from layout31 import identity,supplement
  name,brand,variants=identity(txt,name,brand)
  hint=filename.rsplit('.',1)[0].upper()
  if hint in variants:name=hint
  result=dict(variants=variants,id=hashlib.sha256(blob).hexdigest(),name=name,brand=brand,tech='SiC' if re.search('SiC|Carbide|碳化硅',head) else 'Si' if re.search('IRFP|HEXFET|StrongIRFET|OptiMOS',txt,re.I) else '待确认',pkg=pkg[0] if pkg else '待确认',rev=rev[1] if rev else '—',pages=len(d),items=[])
  for j in range(min(len(d),10)):
   pg=d[j]
   if max(pg.rect)>2200:raise ValueError('页面尺寸超出限制')
   read(pg,result['items'])
  original={r['k'] for r in result['items']}
  if not {'VDSS','RDS(on)','Qg','Coss'}<=original:
   for j in range(min(7,len(d))):supplement(d[j],result['items'],original)
  if brand in ('TI','Vishay','ST','Infineon') and result['tech']=='待确认' and re.search(r'MOSFET|OptiMOS|COOLMOS',txt,re.I):
   result['tech']='Si' if not re.search('GaN|gallium',txt,re.I) else '待确认'
  for p in range(min(7,len(d))):
   words=' '.join(clean(d[p].get_text()).split())
   limit=re.search(r'package limitation current is (\d+)\s*A',words,re.I)
   for r in result['items']:
    if r['k']=='ID' and limit:r['c']+=f" · 注意：封装限流 {limit[1]} A，见 P.{p+1} 脚注"
    if r['k']=='EAS' and r['p']==p+1 and 'device destruction' in words:r['c']+=' · 注意：Typ 为破坏时典型值，超出额定范围，见脚注'
  # Reject a factor-of-1000 conflict between front matter and electrical table.
  ohms=[float(x) for x in re.findall(r'(\d+(?:\.\d+)?)\s*Ω\b',' '.join(head.split()))]
  for item in result['items']:
   if item['k']=='RDS(on)' and item['vals'][2] in ohms:
    item['conflict']=True
    item['c']='注意：与首页 Ω 数值相同，内页标作 mΩ，暂停用于计算。'+item['c']
  from limits35 import supplement_limits
  supplement_limits(d,result['items'],spec)
  if re.search('CoolSiC|SiC Trench',head,re.I):
   from sic310 import supplement as sic_params
   sic_params(d,result,spec)
  return result

def read(pg,out):
 w=[((x+r)/2,(y+b)/2,clean(s)) for x,y,r,b,s,*_ in pg.get_text('words') if clean(s)]
 if not any(s in ('Typ.','Typ','Max.','Value') for x,y,s in w):return
 rects=[a['rect'] for a in pg.get_drawings()]
 h=[r for r in rects if r.height<2 and r.width>8]
 v=[r for r in rects if r.width<2 and r.height>7]
 def span(x,y):
  rr=[r.y0 for r in h if r.x0<x<r.x1]
  return max([b for b in rr if b<y-1] or [y-7]), min([b for b in rr if b>y+1] or [y+7])
 def get(l,r,t,b):return [(x,y,s) for x,y,s in w if l<x<r and t<y<b]
 def add(k,vals,c,a,b,unit=None):
  if all(n is None for n in vals):return
  g,label,u=spec[k]
  if unit and unit!=u:
   if (unit,u) in [('Ω','mΩ'),('nF','pF'),('μC','nC')]:vals=[n*1000 if n!=None else None for n in vals]
   elif (unit,u)==('pC','nC'):vals=[n/1000 if n!=None else None for n in vals]
   elif (unit,u)!=('K/W','°C/W'):return
  out.append(dict(k=k,label=label,group=g,u=u,vals=vals,c=cond(c),p=pg.number+1,box=[round(a/pg.rect.height*100,3),round(b/pg.rect.height*100,3)]))
 seen=set()
 heads=sorted((y,x) for x,y,s in w if s in ('Typ.','Typ'))
 for idx,(hy,hx) in enumerate(heads):
  end=heads[idx+1][0] if idx+1<len(heads) else pg.rect.height
  cols=sorted(set(round(r.x0) for r in v if r.y0-2<=hy<=r.y1+2))
  left=[x for x in cols if x<hx]; right=[x for x in cols if x>hx]
  hasmin=any(abs(y-hy)<5 and s.startswith('Min') for x,y,s in w)
  hasmax=any(abs(y-hy)<5 and s.startswith('Max') for x,y,s in w)
  if len(left)<2+hasmin or len(right)<2+hasmax:continue
  start=left[-1-hasmin]; stop=right[int(hasmax)]; cx=right[1+hasmax]
  limits=[start,left[-1],right[0],stop]
  modern=left[0]>150
  sl,sr=(left[0],start) if modern else (left[0],left[1])
  if sr-sl>115:continue
  for x,y,s in sorted(get(sl,sr,hy+5,end),key=lambda a:a[1]):
   a,b=span((sl+sr)/2,y)
   if b-a>125:continue
   symbol=''.join(z for _,_,z in sorted(get(sl,sr,a,b)))
   k=aliases.get(norm(symbol))
   if not k or (k,a) in seen:continue
   seen.add((k,a))
   values=get(start,stop,a,b)
   lines=[]
   for xx,yy,z in sorted(values,key=lambda a:a[1]):
    n=number(z)
    if n==None:continue
    if not lines or yy-lines[-1][0]>4:lines.append((yy,[None]*3))
    lines[-1][1][0 if xx<limits[1] else 1 if xx<limits[2] else 2]=n
   if not lines:continue
   ua,ub=span((stop+cx)/2,y)
   unit=''.join(dict.fromkeys(z for _,_,z in get(stop,cx,ua,ub)))
   edge=next((x for x in right if x>cx+130),pg.rect.width)
   def note(y):
    ca,cb=span(cx+20,y)
    return rows(get(cx,edge,ca,cb)) if cb-ca<190 else []
   notes=note(y)
   groups=[note(yy) for yy,_ in lines]
   if len(lines)>1 and len(set(map(str,groups)))==len(lines):notes=[' '.join(l) for l in groups]
   elif len(lines)>1 and len(notes)>len(lines):
    merged=[]
    for z in notes:
     if merged and not re.match(r'^(V|T|I|R)[A-Zj ]*\s*=',z):merged[-1]+=' '+z
     else:merged.append(z)
    if len(merged)==len(lines):notes=merged
   if modern:
    desc=' '.join(rows(get(35,sl,a,b)))
   else:desc=' '.join(rows(get(sr,start,a,b)))
   for i,(yy,vals) in enumerate(lines):
    c=notes[i] if len(notes)==len(lines) else ' '.join(notes)
    if k in ('tfr','Qfr') and len(notes)==2*len(lines):c=' '.join(notes[i*2:i*2+2])
    if k in ('trr','Qrr','Irrm') and len(lines)>1 and not modern:
     c=' '.join(rows(get(cx,edge,yy-5,yy+5)))+' · 共用条件见原表'
    if k in ('VGS','RθJA','Eon','Eoff','ID'):c=desc+' · '+c
    if k in ('RDS(on)','VGS(th)','VDSS') and not re.search(r'T\s*[jJC]\s*=',c):
     top=' '.join(rows(get(25,550,0,hy)))
     temp=list(re.finditer(r'T\s*([jJC])\s*=\s*25\s*°C',top));temp=temp[-1] if temp else None
     if temp:c+=' · T'+temp[1]+' = 25 °C (表头)'
    add(k,vals,c,a,b,unit)
 # Earlier IR and Cree ratings tables have a single value column.
 for x,y,s in w:
  if x>120:continue
  line=' '.join(rows(get(30,415,y-4,y+4)))
  tail=' '.join(rows(get(413,496,y-4,y+4)))
  if s in ('ID','IDM','VGS','PD','TJ') and ('@' in line or 'Pulsed' in line or 'Gate-to-Source Voltage' in line or 'Operating' in line or 'Power Dissipation' in line):
   if s=='TJ':tail=' '.join(rows(get(410,499,y-8,y+9)))
   nums=re.findall(r'-?\d+(?:\.\d+)?',tail)
   if nums:
    hi=float(nums[-1])
    add(s,[-hi if '±' in tail else float(nums[0]) if s=='TJ' else None,None,hi],line,y-8,y+9)
  if s in ('Continuous','Pulsed') and 'Drain Current' in line and number(tail)!=None:
   add('ID' if s=='Continuous' else 'IDM',[None,None,float(tail)],line,y-9,y+9)
  if s=='VGS' and 'transient' in line.lower():
   ns=re.fullmatch(r'(-\d+)/\+(\d+)',tail)
   if ns:add('VGS',[float(ns[1]),None,float(ns[2])],line,y-9,y+9)

