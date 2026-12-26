from engine38 import *
from zth37 import scan37,envelope
from zth36 import pack
from electro36 import fit

def assess(pg,brand,name,ref,events):
 text=''.join(clean(pg.get_text()).lower().split())
 sparse=len(text)<125
 if not re.search(r'impedan|thermalrespon|zth|zθ',text) and not (sparse and pg.get_image_info()):return
 if sparse:
  pix=pg.get_pixmap(matrix=pdf.Matrix(2,2),colorspace=pdf.csGRAY)
  if not re.search('impedan|thermal response',ocr(np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width),11),re.I):return
 rgb=render(pg);g=rgb.min(2);H,W=g.shape
 def log(msg):events.append(f'P.{pg.number+1} · '+msg)
 log('找到热图关键词'+('（OCR）' if sparse else ''))
 if brand=='ST':yield from st_frames(pg,g,name,events)
 for p in panels(g):
  l,t,r,b=p['box'];w=r-l;h=b-t
  def cap(y,z):
   return ''.join(clean(pg.get_text(clip=pdf.Rect(max(l-220,0)/4,max(y,0)/4,(r+95)/4,z/4))).lower().split())
  above=cap(t-225,t+5);below=cap(b-2,b+355);area=cap(t-35,b+45)
  if sparse:above=ocr(g[max(0,t-105):t,l-130:r],6).lower().replace(' ','')
  nx,ny=p['nx'],p['ny'];norm=True;side='JC';reason='对数网格推定'
  box=[i/4 for i in p['box']]
  if brand=='TI':
   if not ('impedance' in below or 'impedance' in area or 'impedance' in above) or w<.29*W or len(p['xs'])<30 or len(p['ys'])<24:continue
   axis=ocr(g[t:b,max(0,l-170):l-62].T[:,::-1],6).lower().replace(' ','')
   labels=ocr(g[b+4:b+59,max(0,l-65):r+64],7)
   nums=[number(v.strip('“”‘’~|,\'"')) for v in labels.split()]
   long=any(i==1000 for i in nums) or re.search('1000|1k',labels.lower())
   ja=re.search('qja|jaq|θja|ambient',area) or re.search('ja|j-a',axis)
   jc=re.search('jc|j-c',axis)
   if not nx and '100m' in labels and '10u' in labels:nx=6
   if not nx and ja and '100' in labels:long=True
   if not nx and long:
    starts=[round(math.log10(i)) for i in nums if i and 0<i<=.001]
    if starts:nx=3-min(starts)
    elif ja:nx=round(len(p['xs'])/9)
   legend=ocr(g[t+int(h*.49):b,l+int(w*.64):r],6).lower()
   if long and not jc and (ja or 'typ' in legend or not ref):
    side='JA';end=3
   elif ja and not jc and nx>=6:side='JA';end=3
   elif ref and (nx in (4,5,6) or nx==7 and (jc or 'max' in legend or 'normalizedthermalimpedance' in axis and ny==4 and not ja and 'typ' not in legend)):end={4:-1,5:0,6:0,7:3}[nx]
   else:log('热边界或横轴不明确 · '+axis[:40]);continue
   if nx not in range(4,10) or not ny:log('缺少主刻度');continue
   reason+=' · '+labels[:65]+' · '+axis.split(chr(10))[0][:36]
   axes=[end-nx,end,1-ny,1]
  elif brand=='ST':
   if 'impedan' not in above or abs(w/h-1)>.15 or nx not in (4,5,6) or ny not in (2,3,4):continue
   pkg={'STP':'to220','STW':'to247','STF':'to220fp','STB':'d2pak','STD':'dpak'}.get(name[:3])
   codes=re.findall(r'to220fp|to220|to247|d2pak|i2pak|dpak',above.replace('-',''))
   if codes and pkg and pkg not in codes:log('封装不一致');continue
   if 'maximum' in above:continue
   left=cap(b-5,b+60)
   first=re.search('10-([456])',left)
   if not first or int(first[1])!=nx:log('ST 时间刻度与网格待核');continue
   line=envelope(pg.get_drawings(),box,True)
   if line is None:log('矢量支路不连续');continue
   x,y=line;top=round((y[-1]-t/4)*4*ny/h)
   if top not in (0,1):continue
   lab=clean(pg.get_text(clip=pdf.Rect(l/4-25,b/4-10,l/4,b/4+2)))
   if re.search('-[1234]',lab) and str(top-ny) not in lab:log('纵轴冲突');continue
   out=pack(pg,box,[-nx,0,top-ny,top],x,y,True,'相对图框 · 矢量包络 · 端点推定')
   if out:yield side,out
   continue
  elif 'impedance' in below and ('junction-to-case' in below or 'junction-to-ambient' in below) and w>1.3*h:
   if 'normalized' in area:
    log('归一化多边界图需手工确认单脉冲');continue
   else:
    if not ref or 'case' not in below:continue
    norm=False
    count=len(p['xs']);rows=len(p['ys'])
    if count<40 or rows<15:continue
    nx=6 if count>=48 or nx==6 and count>=46 else 5
    ny=round(rows/9) if rows>=24 else 2
    if rows in range(29,32) and nx==5:ny=4
    top=int(ref>=1)
    end=1 if nx==6 else (-1 if ny==4 else 0)
    axes=[end-nx,end,top-ny,top]
  elif ('impedance' in above or 'zthjc' in area or 'junctiontocase' in area) and ('singlepulse' in area or sparse or 'junctiontocase' in area):
   if 'ambient' in area or not ny and len(p['ys'])<25:continue
   norm=False
   if not nx and 'junctiontocase' in area and len(p['xs'])==7:nx=6
   if not nx:continue
   ny=ny or round(len(p['ys'])/9)
   ticks=cap(b,b+65)
   start=re.search(r'10-?([456])',ticks)
   if not start and not sparse and 'junctiontocase' not in area:continue
   u=-int(start[1]) if start else (-5 if sparse else -6)
   top=int('101singlepulse' in text or '101zth' in area or sparse or (ref or 0)>1)
   if 'junctiontocase' in area:top=0
   axes=[u,u+nx,top-ny,top]
   reason='指数拼接与网格推定' if start else 'OCR 图题与网格推定'
  else:continue
  goal=(axes[-1]-math.log10(1 if norm else ref or .8))/ny
  crop=rgb[t:b,l:r].copy()

  path=next(tracks(crop,goal),None)
  if not path:log(side+' 栅格路径断裂');continue
  x,y,support=path
  out=pack(pg,box,axes,(x*w+l)/4,(y*h+t)/4,norm,'连续追踪 · '+reason)
  if out and not norm and np.diff(np.log10(out['data']),axis=0)[:,1].max()>.22:log('曲线跳变，需手动标定');continue
  if not out:log(side+' 端点或单调性未通过');continue
  if not norm and ref and abs(out['data'][-1][1]/ref-1)>.27:log('绝对值与 RθJC 不符');continue
  out['support']=support
  yield side,out

def scan38(doc,brand,name,params):
 s=scan37(doc,brand,name);events=s['diagnosis']=[]
 if not s['ref']:
  for pg in list(doc)[:4]:
   m=re.search(r'junction.to.case\s*(?:thermal resistance)?\s*\(\d\)\s*([\d.]+)\s*°c/w',' '.join(clean(pg.get_text()).lower().split()))
   if m and re.fullmatch(r'\d+(?:\.\d+)?',m[1]):s['ref']=dict(value=float(m[1]),p=pg.number+1,text=m[0]);break
 ref=(params.get('jc') or s['ref'] or {}).get('value')
 s['jaCurve']=None
 if not s['curve'] or brand=='Vishay':
  for pg in list(doc)[1:18]:
   if s['curve'] and 'junction-to-ambient' not in ''.join(pg.get_text().lower().split()):continue
   for side,z in assess(pg,brand,name,ref,events):
    key='curve' if side=='JC' else 'jaCurve'
    if not s[key]:s[key]=z
   if s['curve'] or s['jaCurve']:break
 for k,f in [('curve','fit'),('jaCurve','jaFit')]:
  if s[k]:
   try:s[f]=fit(s[k])
   except (ValueError,RuntimeError):s[f]=None
 if not s['curve'] and not s['jaCurve']:
  events.append('未定位热阻抗图题，请手动选择页面' if not events else '未通过图框、刻度或路径检查，请用曲线标定复核')
 return s


def correction(line):
 data=np.asarray(line['points'],float)
 if len(data)<10 or np.min(data)<=0 or not np.isfinite(data).all() or np.any(np.diff(data[:,0])<=0) or np.min(np.diff(np.log10(data[:,1])))<-.13:raise ValueError('单脉冲至少需 10 个正值点，时间递增且不得明显回落')
 norm=line['unit']=='×'
 if norm and not .76<data[-1,1]<1.27:raise ValueError('归一化尾部应接近 1，请核对刻度')
 l,t,r,b=line['box'];a,z,m,n=line['axes']
 def frac(x,u,v,ax):return np.log(x/u)/np.log(v/u) if ax in line['logs'] else (x-u)/(v-u)
 x=l+(r-l)*frac(data[:,0],a,z,'x');y=b-(b-t)*frac(data[:,1],m,n,'y')
 curve=dict(page=line['p'],box=line['box'],axes=line['axes'],size=line['size'],data=line['points'],xy=np.c_[x,y].tolist(),method='人工复核 · '+line['method']+' · '+line['note'],normalized=norm,logs=line['logs'])
 h=fit(curve)
 if h['worst']>25 or h['rms']>10:raise ValueError('标定曲线拟合残差超限，请复核支路和刻度')
 return dict(curve=curve,fit=h)




def st_frames(pg,g,name,events):
 from zth36 import clusters
 W=pg.rect.width;H=pg.rect.height
 for l,t,r,b,w,*_ in pg.get_text('words'):
  if 'impedan' not in w.lower():continue
  left=max(0,(l+r)/2-.28*W);right=min(W,(l+r)/2+.28*W)
  low=int((b+8)*4);high=int(min(H,b+.255*H)*4)
  x0=int(left*4)
  a=g[low:high,x0:int(right*4)]<246
  if not a.size:continue
  xs=clusters(a.mean(0)>.44)
  if len(xs)<20:continue
  # Rows and columns must have support across the panel, not just a border.
  xx=np.array(xs);xx=xx[[sum(abs(xx-i)<.055*4*W)>=4 for i in xx]]
  if len(xx)<20:continue
  L,R=xx[0],xx[-1];ys=clusters(a[:,L:R].mean(1)>.48)
  if len(ys)<13:continue
  ys=[v for v in ys if v-ys[0]<1.065*(R-L)]
  T,B=ys[0],ys[-1]
  if not .93<(R-L)/(B-T)<1.15:continue
  cap=''.join(pg.get_text(clip=pdf.Rect(left,t-5,right,(low+T)/4+2)).lower().split()).replace('-','').replace('²','2')
  codes=re.findall(r'to220fp|to220|to247|d2pak|i2pak|dpak',cap)
  pkg={'STP':'to220','STW':'to247','STF':'to220fp','STB':'d2pak','STD':'dpak'}.get(name[:3])
  if codes and (not pkg or pkg not in codes):events.append(f'P.{pg.number+1} · 图题封装与器件不匹配');continue
  if 'maximum' in cap:continue
  q=a[T:B+1,L:R+1]
  nx=decades(q,[4,5,6]);ny=decades(q.T[:,::-1],[2,3])
  if not ny and abs(len(ys)-19)<=2:ny=2
  if not nx or not ny or abs(len(ys)-ny*9-1)>5:continue
  box=[(L+x0)/4,(T+low)/4,(R+x0)/4,(B+low)/4]
  u,v,j,k=box
  lab=clean(pg.get_text(clip=pdf.Rect(u-22,k-9,u-1,k+3)))
  if re.search('-[1234]',lab) and str(-ny) not in lab:continue
  line=envelope(pg.get_drawings(),box,True)
  if line is None:continue
  x,y=line
  z=pack(pg,box,[-nx,0,-ny,0],x,y,True,'局部投影 · ST 归一化端点推定，请复核')
  if z:yield 'JC',z



