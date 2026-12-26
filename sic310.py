"""Infineon CoolSiC mixed raster and selectable-text plots. Return review candidates only."""
import re
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from scipy.ndimage import median_filter
import threading
local=threading.local()
def ocr(a,digits=False):
 import tesserocr as ts
 if not hasattr(local,'api'):
  local.api=ts.PyTessBaseAPI(path=str(Path(__file__).parent/'tessdata'),lang='eng',psm=ts.PSM.SINGLE_LINE)
 api=local.api
 api.SetVariable('tessedit_char_whitelist','0123456789. ' if digits else '')
 im=Image.fromarray(a)
 if im.height<35:im=im.resize((im.width*2,im.height*2))
 api.SetImage(ImageOps.expand(im,8,255))
 return api.GetUTF8Text().strip()
def runs(mask,gap=1):
 a=np.flatnonzero(mask)
 return [] if not a.size else [int(round(v.mean())) for v in np.split(a,np.flatnonzero(np.diff(a)>gap)+1)]
def render(pg,rect,zoom=3):
 import pymupdf as pdf
 pm=pg.get_pixmap(matrix=pdf.Matrix(zoom,zoom),colorspace=pdf.csGRAY,clip=rect)
 return np.frombuffer(pm.samples,np.uint8).reshape(pm.height,pm.width),pm.x,pm.y
def panels(pg):
 for i in pg.get_image_info():
  l,t,r,b=i['bbox'];w=r-l;h=b-t
  if 500<h<710 and w>400:
   whole,_,_=render(pg,(l,t,r,b),1.5)
   rules=runs((whole<150).mean(1)>.55,3)
   mid=min((x for x in rules if .48*len(whole)<x<.58*len(whole) and any(14<z-x<43 for z in rules)),key=lambda x:abs(x/len(whole)-.515),default=len(whole)//2)
   yield from blocks(pg,l,t,w,t+mid/1.5-2)
   yield from blocks(pg,l,t+mid/1.5-2,w,b)
  elif 214<=w and 200<=h<=370 and t>=45:yield from blocks(pg,l,t,w,b)
def blocks(pg,l,t,w,b):
  for j in range(2 if w>405 else 1):
   x=l+w*j/2
   a,u,v=render(pg,(x,t,x+(w/2 if w>405 else w),b))
   if a.size<10000:continue
   # the title sits between the first two dark table rules
   lines=runs((a[:125]<145).mean(1)>.55,4)
   if len(lines)<2 or not 27<lines[1]-lines[0]<96:continue
   crop=a[lines[0]+4:lines[1]-3,8:-9].copy()
   crop[:,(crop<135).mean(0)>.91]=255
   title=ocr(crop)
   yield title,a,u,v,lines[1]
def grid(a,start):
 z=a[start+9:int(.91*len(a)),int(.104*a.shape[1]):int(.97*a.shape[1])]
 xs=runs((z<247).mean(0)>.62,4)
 ys=runs((z<247).mean(1)>.57,4)
 return np.array(xs)+int(.104*a.shape[1]),np.array(ys)+start+9

def supplement(doc,result,spec):
 head=doc[0].get_text()
 if not re.search('CoolSiC|SiC Trench',head,re.I):return
 m=re.search(r'(?<![A-Z0-9])A?IM[A-Z]{1,5}\d{2,3}R(?:\d{3}|\dK\d)M\d[A-Z0-9]*',head)
 if m and result['name'].startswith('PDF-'):result.update(name=m[0],brand='Infineon',tech='SiC')
 for letter,v,num,unit in re.findall(r'([QE])oss\s*(?:,\s*typ)?\s*@\s*(\d+)\s*V\s+(\d+(?:\.\d+)?)\s*(nC|[μµ]J)',head):
  key=letter+'oss'
  if (letter=='Q')!=(unit=='nC'):continue
  group,label,u=spec[key]
  other=next((i for i in result['items'] if i['k']==key and i['vals'][1]==float(num)),None)
  if other:
   if not re.search(r'V(?:DS|DD)\s*=',other['c']):other['c']+=f' · VDS = {v} V（首页同值）'
  else:
   bbox=next(([round(100*y/doc[0].rect.height,2),round(100*b/doc[0].rect.height,2)] for x,y,r,b,word,*_ in doc[0].get_text('words') if word==num and y>300),[45,84])
   result['items'].append(dict(k=key,p=1,box=bbox,c=f'VDS = {v} V · 首页摘要，仅供核对',vals=[None,float(num),None],group=group,label=label,u=u))
 seen={r['k'] for r in result['items']}
 for pg in list(doc)[1:6]:
  words=pg.get_text('words')
  for x,y,_,_,s,*_ in words:
   k={'IDDC':'ID','IDM':'IDM','Rth(j-c)':'RθJC','Rth(j-a)':'RθJA','RDS(on)':'RDS(on)'}.get(s)
   old=300<x<340 and pg.number<4
   if old and re.fullmatch('ID,pulse[0-9]*',s):k='IDM'
   if old and s=='ID':k='ID'
   if not k or k in seen or not (140<x<205 or old):continue
   row=sorted((l,t) for l,h,r,b,t,*_ in words if abs(h-y)<(10 if old and k=='IDM' else 4))
   legacy=old or (k.startswith('Rθ') and any(l>340 and t=='-' for l,t in row))
   if k=='RDS(on)' and not any(400<l<506 and t[0].isdigit() for l,t in row):
    temp=next((h for l,h,r,b,t,*_ in words if 205<l<370 and abs(h-y)<24 and t=='25°C'),None)
    if temp is None:continue
    sub=[(l,t) for l,h,r,b,t,*_ in words if abs(h-temp)<4 and l>205]
    row=[(l,t) for l,t in row if l<390]+sub
    if any(t in ('mΩ','mΩ') for l,h,r,b,t,*_ in words if l>500 and -15<h-y<65):row.append((525,'mΩ'))
    legacy=True
   nums=[float(t) for l,t in row if (394 if legacy else 450)<l<(510 if legacy else 535) and re.fullmatch(r'\d+(?:\.\d+)?',t)]
   if not nums or len(nums)>2 or min(nums)<=0 or nums!=sorted(nums):continue
   group,label,u=spec[k]
   if not any(l>(500 if legacy else 535) and t.replace('Ω','Ω').replace('K/W','°C/W')==u for l,t in row):continue
   vals=[None,nums[0] if len(nums)==2 else None,nums[-1]]
   if k=='RDS(on)' and len(nums)==1:continue
   note=' '.join(t for l,t in row if l<140 or 205<l<(390 if legacy else 430))
   result['items'].append(dict(k=k,p=pg.number+1,box=[max(0,(y-6)*100/pg.rect.height),min(100,(y+32)*100/pg.rect.height)],c=note+' · 限制和完整条件见原表',vals=vals,group=group,label=label,u=u))
   seen.add(k)

 if not seen:
  try:
   from sictable import candidates
   result['ocrRows']=candidates(doc,spec)
  except (ImportError,RuntimeError,ValueError,OSError):
   result['ocrRows']=[]

def pixelaxes(a,start,k):
 xs,ys=grid(a,start)
 if len(xs)<4 or len(ys)<5:return
 h,w=a.shape
 if ys[-1]-ys[-2]>2.5*np.median(np.diff(ys)) and ys[-1]>.86*h:ys=ys[:-1]
 while xs[-1]>.95*w:xs=xs[:-1]
 l,r,t,b=map(int,[xs[0],xs[-1],ys[0],ys[-1]])
 if r-l<w*.58 or b-t<h*.55 or np.std(np.diff(xs))>np.mean(np.diff(xs))*.11:return
 ticks=[int(s) for s in re.findall(r'\d+',ocr(a[b+4:b+35,l-22:r+38],True))]
 if len(ticks)<3:return
 # require consistent zero-based voltage labels
 step=np.median(np.diff(ticks))
 if step<=0 or ticks[0]!=0 or sum(v==i*step for i,v in enumerate(ticks))<max(3,len(ticks)-1) or ticks[-1]!=(len(ticks)-1)*step:return
 if (len(xs)-1)%(len(ticks)-1):return
 if k=='Coss':
  decades=round((len(ys)-1)/9)
  if not 2<=decades<=5 or len(ys)!=9*decades+1:return
  if np.max(abs(np.diff(ys[::9])/(b-t)*decades-1))>.04:return
  mi,ma=1,10**decades
 else:
  top=ocr(a[t-16:t+18,l-76:l-3],True)
  if not re.fullmatch(r'\d+(?:\.\d+)?',top):return
  mi,ma=0,float(top)
  if not ma or np.std(np.diff(ys))>.13*np.mean(np.diff(ys)):return
 return (l,t,r,b),[0,ticks[-1],mi,ma],'y' if mi else ''

def textplots(pg):
 words=pg.get_text('words')
 for left in [0,298]:
  for top in [75,405]:
   part=[((x+r)/2,(y+b)/2,s) for x,y,r,b,s,*_ in words if left<=x<left+298 and top<y<top+345]
   title=' '.join(s for x,y,s in part if y<top+96).lower()
   if 'capacitance as' in title:k='Coss'
   elif 'stored energy' in title and 'oss' in title:k='Eoss'
   elif 'output charge' in title and 'oss' in title:k='Qoss'
   else:continue
   nums=[(x,y,float(s)) for x,y,s in part if re.fullmatch(r'\d+(?:\.\d+)?',s)]
   for x,y,n in nums:
    if y<top+255:continue
    xx=sorted((u,v) for u,h,v in nums if abs(h-y)<2)
    if len(xx)<3 or x!=xx[0][0]:continue
    yy=sorted((h,v) for u,h,v in nums if x-24<u<x-2 and y-250<h<y-5)
    if len(yy)<3:continue
    while len(yy)>3 and yy[0][1]<=yy[1][1]:yy.pop(0)
    if not 150<yy[-1][0]-yy[0][0]<240:continue
    logs='xy' if k=='Coss' else ''
    def ok(seq):
     px,vals=np.array(seq).T
     if logs:
      if min(vals)<=0:return False
      vals=np.log10(vals)
     return np.all(np.diff(px)>5) and np.all(abs(np.diff(vals)/np.diff(px)/((vals[-1]-vals[0])/(px[-1]-px[0]))-1)<.09)
    if not ok(xx) or not ok(yy) or xx[-1][1]<=n or yy[0][1]<=yy[-1][1]:continue
    yield k,[x,yy[0][0],xx[-1][0],yy[-1][0]],[n,xx[-1][1],yy[-1][1],yy[0][1]],logs
    break

def trace(a,axes,logs,k):
 h,w=a.shape
 points=[]
 for x in range(6,w-5,3):
  part=a[:,max(0,x-5):x+6]
  ys=runs((part<130).any(1),5)
  ys=[v for v in ys if 4<v<h-4]
  if k=='Coss':
   if len(ys)>3 and x<.35*w and ys[2]>.69*h and ys[1]<.28*h:ys=ys[:3]
   if len(ys)!=3:continue
   y=ys[1]
  else:
   if len(ys)>1 and x<.45*w and ys[-2]<.21*h:ys=ys[-1:]
   if len(ys)!=1:continue
   y=ys[0]
  points.append([x/w,1-y/h])
 if len(points)<20:return
 z=np.array(points);p=z[:,1]
 z=z[abs(p-median_filter(p,7,mode='nearest'))<.034]
 if len(z)<20:return
 z=max(np.split(z,np.flatnonzero(np.diff(z[:,0])>.18)+1),key=len)
 if len(z)<20:return
 # Reject border and legend switches. Keep only a contiguous observed branch.
 dy=np.diff(z[:,1])
 jumps=dy*np.log10(axes[3]/axes[2])>.10 if k=='Coss' else (dy<-.02)|(dy>.12)
 if jumps.any():z=max(np.split(z,np.flatnonzero(jumps)+1),key=len)
 if len(z)<20:return
 x,y=z.T
 if x[-1]-x[0]<.65 or np.diff(x).max()>.22:return
 if np.ptp(y)<.025:return
 if (np.corrcoef(x,y)[0,1] * (-1 if k=='Coss' else 1))<.65:return
 def scale(q,i,tag):
  l,r=axes[i:i+2]
  return l*(r/l)**q if tag in logs else l+(r-l)*q
 return np.c_[scale(x,0,'x'),scale(y,2,'y')].round(6).tolist()
def scan(doc):
 result=[];pages={}
 def add(pg,k,box,axes,logs,a):
  pts=trace(a,axes,logs,k)
  if not pts:return
  result.append(dict(k=k,p=pg.number+1,unit={'Coss':'pF','Eoss':'μJ','Qoss':'nC'}[k],axes=axes,logs=logs,box=box,size=[pg.rect.width,pg.rect.height],points=pts,method='自动识别 · SiC 图像',note='图像候选 · 请核对坐标、图例及原图',fig=k))
 for pg in list(doc)[5:16]:
  p=pg.number+1
  text=' '.join(pg.get_text().lower().split())
  for label,pat in [('Coss',r'typical capacitance as|典型电容随|ciss coss crss'),('Eoss',r'typical c\s*oss stored energy|典型.*?储存能量'),('Qoss',r'typical q\s*oss output charge'),('RDS(on)',r'typical on-state resistance as a function of junction|典型导通电阻随结温')]:
   if re.search(pat,text):pages.setdefault(p,[]).append(label)
  if 'qoss' in text and 'eoss' in text:
   from sicgrid import paired_vectors
   for vector in paired_vectors(pg):
    pages.setdefault(p,[]).append(vector['k'])
    result.append(vector)
  for k,box,axes,logs in textplots(pg):
   pages.setdefault(p,[]).append(k)
   l,t,r,b=box
   a,u,v=render(pg,(l,t-8,r,b+8),4)
   edges=[e for e in runs((a<140).mean(1)>.72,4) if 9<e<len(a)-9]
   if len(edges)>=2 and edges[0]<72 and edges[-1]>len(a)-72:
    box=[l,(v+edges[0])/4,r,(v+edges[-1])/4]
   if logs=='xy':
    # Extend up to the visible plot border, retaining the calibrated tick spacing.
    a,u,v=render(pg,(l,box[1],min(r+32,pg.rect.width),box[3]),4)
    ends=runs((a<135).mean(0)>.65,3)
    if ends and 3<(u+ends[-1])/4-r<28:
     box[2]=(u+ends[-1])/4
     axes[1]=axes[0]*(axes[1]/axes[0])**((box[2]-l)/(r-l))
   add(pg,k,box,axes,logs,render(pg,box,4)[0])
  if 'diagram' in text and 'capacitanc' in text:
   from sicgrid import layers
   result.extend(layers(pg,pages.get(p,[]),render,trace))
  for info in pg.get_image_info():
   l,t,r,b=info['bbox']
   if not (210<r-l<285 and 215<b-t<315):continue
   title=' '.join(s for x,y,_,_,s,*_ in pg.get_text('words') if l-18<x<r and t-82<y<t).lower()
   if 'capacitance as' not in title:continue
   a,u,v=render(pg,info['bbox'],4)
   xs=runs((a<135).mean(0)>.55,6);ys=runs((a<135).mean(1)>.55,6)
   if len(xs)!=2 or len(ys)!=2:continue
   l,r=xs;t,b=ys
   if l<94 or b-t<650 or r-l<620:continue
   values=ocr(a[b+22:b+69,l-42:r+46],True).split()
   if len(values)<3 or not all(re.fullmatch(r'\d+(?:\.\d+)?',n) for n in values):continue
   values=np.array(values,float)
   if min(values)<=0 or not np.allclose(values[1:]/values[:-1],10):continue
   ticks=runs((a[:,l-98:l-6]<125).any(1),11)
   if len(ticks)<4 or np.std(np.diff(ticks))>6:continue
   checks=[]
   for j,y in enumerate(ticks[1:-1],1):
    label=ocr(a[y-19:y+19,l-94:l-6],True).strip('.')
    if re.fullmatch('10*',label):checks.append(len(label)-1+j)
   if len(checks)<2 or len(set(checks))!=1:continue
   box=[(u+l)/4,(v+t)/4,(u+r)/4,(v+b)/4]
   axes=[float(values[0]),float(values[-1]),10**(checks[0]-len(ticks)+1),10**checks[0]]
   add(pg,'Coss',box,axes,'xy',a[t:b,l:r])
  for title,a,u,v,start in panels(pg):
   s=title.lower()
   if 'resistance' in s and 'on-state' in s:
    from sicgrid import temperature
    temp=temperature(a,start,grid,ocr,runs)
    if temp:
     (l,t,r,b),axes,points,note=temp
     result.append(dict(k='RDS(on)',p=p,unit='×',axes=axes,logs='',box=[(u+l)/3,(v+t)/3,(u+r)/3,(v+b)/3],size=[pg.rect.width,pg.rect.height],points=points,method='自动识别 · 温度特性',note=note,fig='RDS(on)'))
     pages.setdefault(p,[]).append('RDS(on)')
    continue
   if 'capacitanc' in s:k='Coss'
   elif 'stored energy' in s and 'oss' in s:k='Eoss'
   elif 'output charge' in s and 'oss' in s:k='Qoss'
   elif 'on-state resistance' in s and 'temperature' in s:k='RDS(on)'
   else:continue
   pages.setdefault(p,[]).append(k)
   if k=='RDS(on)':continue
   from sicgrid import axes as gridaxes
   cal=gridaxes(a,start,k,grid,ocr)
   if not cal and k!='Coss':cal=pixelaxes(a,start,k)
   if cal:
    (l,t,r,b),axes,logs=cal
    add(pg,k,[(u+l)/3,(v+t)/3,(u+r)/3,(v+b)/3],axes,logs,np.where(a[t:b,l:r]<85,a[t:b,l:r],255).astype('uint8'))
 if not any('Coss' in keys for keys in pages.values()):
  # Older raster layouts place their captions underneath each plot.
  for pg in list(doc)[6:14]:
   for i in pg.get_image_info():
    l,t,r,b=i['bbox']
    if r-l<450 or not 245<b-t<375:continue
    for x in [l,(l+r)/2]:
     title=ocr(render(pg,(x,t,x+(r-l)/2,t+18),4)[0]).lower()
     if 'capacitance' in title:
      pages.setdefault(pg.number+1,[]).append('Coss')
      break
     a,_,_=render(pg,(x,t+.74*(b-t),x+(r-l)/2,b))
     for z in runs((a<115).mean(1)>.023,5):
      if z<15 or z>len(a)-18:continue
      line=ocr(a[z-20 if z>=20 else 0:z+20]).lower()
      if 'capacitance' in line:
       pages.setdefault(pg.number+1,[]).append('Coss')
       break
   if 'Coss' in pages.get(pg.number+1,[]):break
 return result,[[p,list(dict.fromkeys(keys))] for p,keys in pages.items()]


def screen(candidates,items,errors):
 """Withhold inconsistent traces. Never rescale using the value used to check them."""
 kept=[]
 for s in candidates:
  issue=False
  if s['k'] in ('Qoss','Eoss','Coss'):
   x,y=np.array(s['points']).T
   for item in items:
    if item['k']!=s['k'] or not item['vals'][1]:continue
    m=re.search(r'V(?:DS|DD)\s*=\s*(\d+(?:\.\d+)?)\s*V',item['c'])
    if not m:continue
    v=float(m[1])
    if x[0]<=v<=x[-1] and abs(np.interp(v,x,y)/item['vals'][1]-1)>.25:
     issue=True
  if issue:errors.append(f"P.{s['p']} {s['k']} 与同电压表值偏差超过 25%，已隐藏，请核对图例与量程")
  else:kept.append(s)
 return kept



