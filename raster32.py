"""Raster plot recovery in PDF page coordinates, with local tick OCR."""
from pathlib import Path
import math,re
import numpy as np
from scipy import ndimage as ndi
from parser import pdf,clean
S=4
def runs(bits):
    edges=np.flatnonzero(np.diff(np.r_[False,bits,False].astype('i1')))
    return list(zip(edges[::2],edges[1::2]))
def grid(pixels,wide=False):
    # Connected horizontal and vertical long runs separate neighbouring panels.
    mask=pixels<238
    def bars(axis):
        filled=ndi.maximum_filter1d(mask,7,axis=axis)
        core=ndi.minimum_filter1d(filled,48*S,axis=axis,mode='constant')
        return ndi.maximum_filter1d(core,48*S-3,axis=axis)
    h,v=bars(1),bars(0)
    # Discard full page dividers and framing rules.
    for arr in (h,v.T):
        for i in np.flatnonzero(arr.sum(axis=1)>(.94*pixels.shape[1] if wide else 248*S)):
            for l,r in runs(arr[i]):
                if r-l>(.94*pixels.shape[1] if wide else 248*S):arr[i,l:r]=0
    labels,_=ndi.label(ndi.maximum_filter(h|v,5))
    for sy,sx in ndi.find_objects(labels):
        if not (85*S<sx.stop-sx.start<(.94*pixels.shape[1] if wide else 263*S) and 76*S<sy.stop-sy.start<(.62*pixels.shape[0] if wide else 275*S)):continue
        def reps(proj,start):
            return [int(start+(l+r-1)//2) for l,r in runs(proj>.40)]
        xs=reps(v[sy,sx].mean(axis=0),sx.start)
        ys=reps(h[sy,sx].mean(axis=1),sy.start)
        if len(xs)<4 or len(ys)<4:continue
        if xs[-1]-xs[0]<83*S or ys[-1]-ys[0]<70*S:continue
        yield [xs[0],ys[0],xs[-1],ys[-1]],xs,ys


def render(pg):
    pix=pg.get_pixmap(matrix=pdf.Matrix(S,S),colorspace=pdf.csRGB)
    return np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,3)
def tick_image(gray,box):
    from PIL import Image
    l,t,r,b=box
    lab=gray[t-5*S:b+5*S,l-25*S:l-5]
    hor=gray[b+5:b+12*S,l-10*S:r+10*S]
    return Image.fromarray(lab),Image.fromarray(hor)
ocr=None
def recognize(image,mode=6):
    global ocr
    import tesserocr as tr
    if ocr is None:
        ocr=tr.PyTessBaseAPI(path=str(Path(__file__).parent/'tessdata'),lang='eng')
        ocr.SetVariable('tessedit_char_whitelist','0123456789.-')
    ocr.SetPageSegMode(mode)
    ocr.SetImage(image)
    return ocr.GetUTF8Text().strip()


def read_tick(a):
    from PIL import Image
    if not a.size or a.min()>205:return None
    ys,xs=np.where(a<228)
    if len(ys)<8:return None
    crop=a[ys.min():ys.max()+1,xs.min():xs.max()+1]
    if min(crop.shape)<3:return None
    crop=np.clip((crop.astype(float)-crop.min())*255/max(1.,255.-crop.min()),0,255).astype('uint8')
    im=Image.fromarray(np.pad(crop,6,constant_values=255))
    s=recognize(im.resize((im.width*2,im.height*2)),7).replace(' ','').strip('.')
    if re.fullmatch(r'-?\d+(?:\.\d+)?',s) and len(s)<8:return float(s)
def ticks(g,box,xs,ys):
    l,t,r,b=box
    xlab=[];ylab=[]
    for j,x in enumerate(xs):
        dist=min(x-xs[j-1] if j else 150,xs[j+1]-x if j+1<len(xs) else 150)
        width=min(40,dist//2)
        v=read_tick(g[b+6:b+37,x-width:x+width])
        if v!=None:xlab.append((x,v))
    for j,y in enumerate(ys):
        dist=min(y-ys[j-1] if j else 100,ys[j+1]-y if j+1<len(ys) else 100)
        width=min(16,dist//2)
        v=read_tick(g[y-width:y+width,l-65:l-5])
        if v!=None:ylab.append((y,v))
    return xlab,ylab


def fit(labels,lo,hi,horizontal):
    # Consensus fit suppresses missing minus signs, merged numbers and OCR errors.
    if len(labels)<3:return None
    x,y=np.array(labels).T
    best=None
    for i in range(len(x)):
        for j in range(i):
            if abs(x[i]-x[j])<.25*(hi-lo):continue
            slope=(y[i]-y[j])/(x[i]-x[j])
            if (slope>0)!=horizontal or not slope:continue
            good=np.abs((y-y[i])/slope-(x-x[i]))<5
            if good.sum()<3 or np.ptp(x[good])<.30*(hi-lo):continue
            k,b=np.polyfit(x[good],y[good],1)
            u,v=k*lo+b,k*hi+b
            if horizontal:
                if not (-145<u<-5 and 90<v<280):continue
            elif not (1.25<u<6 and -.1<v<.85):continue
            score=(good.sum(),np.ptp(x[good]))
            if best is None or score>best[0]:best=(score,[float(u),float(v),int(good.sum())])
    return best[1] if best else None

def calibrate(gray,words,box,xs,ys):
    l,t,r,b=box;tx=[];ty=[]
    for x,y,z in words:
        if not re.fullmatch(r'-?\d+(?:\.\d+)?',z):continue
        if l-14<=x<=r+12 and b+8<y<b+56:tx.append((x,float(z)))
        if l-85<x<l-4 and t-8<y<b+8:ty.append((y,float(z)))
    xf=fit(tx,l,r,True);yf=fit(ty,t,b,False)
    mode='文字刻度'
    if not xf or not yf:
        a,c=ticks(gray,box,xs,ys)
        xf=xf or fit(a,l,r,True);yf=yf or fit(c,t,b,False);mode='OCR'
    if xf and not yf and len(c)>=4 and max(y for _,y in c)>10:
        yf=fit([(x,y/10) for x,y in c],t,b,False)
        if yf:mode='OCR · 小数点待核对'
    if not xf or not yf:return None
    return [xf[0],xf[1],yf[1],yf[0]],mode,[xf[2],yf[2]]

def layers(rgb):
    a=rgb.astype(float)/255
    saturated=np.ptp(a,axis=2)>.28
    colors=[]
    for j,key in enumerate(['红','绿','蓝']):
        mask=(a[:,:,j]-np.max(np.delete(a,j,axis=2),axis=2)>.16)&saturated
        if mask.any(axis=0).mean()>.40:colors.append((key,mask.astype(float)))
    if colors:return colors
    ink=1-a.mean(axis=2)
    for axis in (0,1):
        # Remove long straight rules, retaining dark oblique strokes.
        span=max(45,int(ink.shape[axis]*.61))
        mask=ndi.maximum_filter1d(ink,5,axis=axis)
        mask=ndi.minimum_filter1d(mask,span,axis=axis,mode='constant')
        mask=ndi.maximum_filter1d(mask,span-2,axis=axis)
        ink=np.maximum(0,ink-mask)
    labels,_=ndi.label(ndi.maximum_filter(ink>.24,5))
    for i,sl in enumerate(ndi.find_objects(labels),1):
        if sl[1].stop-sl[1].start<20:ink[sl][labels[sl]==i]=0
    return [('黑',ink)]

def repair(x,y,noise,weak=None):
    """Replace only isolated excursions or short unsupported bridges."""
    fixed=y.copy();flags=np.zeros(len(y),bool)
    for j in range(2,len(y)-2):
        f=np.arange(j-2,j+3)
        if max(np.diff(x[f]))>5*min(np.diff(x[f])):continue
        trend=np.interp(x[j],x[[j-1,j+1]],y[[j-1,j+1]])
        scale=max(noise,abs(y[j-1]-y[j-2]),abs(y[j+2]-y[j+1]))
        if (y[j]-y[j-1])*(y[j+1]-y[j])<0 and abs(y[j]-trend)>3*scale and abs(y[j+1]-y[j-1])<3*scale:
            flags[j]=True
    if weak is not None:
        for i,j in runs(weak):
            if 0<i and j<len(y) and j-i<=max(3,len(y)//35):flags[i:j]=True
    if flags.any():fixed[flags]=np.interp(x[flags],x[~flags],y[~flags])
    changed=np.flatnonzero(abs(fixed-y)>1e-8)
    return fixed,changed.tolist()

def path32(layer,direction=-1):
    # Maximise accumulated support with bounded vertical velocity on a 2 px grid.
    h,w=layer.shape
    ink=ndi.gaussian_filter(layer,.95)[::2,::2]
    h,w=ink.shape
    if ink.max()<.12:return
    ink=np.minimum(ink/max(.35,np.quantile(ink,.997)),1)
    rows=np.arange(h)
    shift=np.arange(-4,5)[:,None]
    before=np.clip(rows+shift,0,h-1)
    penalty=.08*abs(shift)+.85*np.maximum(direction*shift,0)
    cost=np.zeros(h)
    back=np.empty((w,h),np.int16)
    for j in range(w):
        scores=cost[before]-penalty
        k=scores.argmax(axis=0)
        cost=scores[k,rows]+ink[:,j]
        back[j]=before[k,rows]
    pos=np.empty(w,int);pos[-1]=cost.argmax()
    for j in range(w-1,0,-1):pos[j-1]=back[j,pos[j]]
    ok=ink[pos,np.arange(w)]>.23
    good=np.flatnonzero(ndi.uniform_filter1d(ok.astype(float),9)>.45)
    if len(good)<.44*w:return
    a,b=good[0],good[-1]+1
    while a<b and not ok[a]:a+=1
    while b>a and not ok[b-1]:b-=1
    if b-a<.50*w or ok[a:b].mean()<.54:return
    if max([j-i for i,j in runs(~ok[a:b])]+[0])>.12*w:return
    xx=np.arange(a,b)
    idx=np.clip(pos[xx]+np.arange(-2,3)[:,None],0,h-1)
    mass=ink[idx,xx]
    yy=np.divide((mass*idx).sum(0),mass.sum(0),out=pos[xx].astype(float),where=mass.sum(0)>0)
    return xx*2,yy*2,~ok[a:b]

def page_candidates(pg):
    words=[((l+r)*S/2,(t+b)*S/2,clean(s)) for l,t,r,b,s,*_ in pg.get_text('words')]
    caps=[]
    for x,y,s in words:
        if 'resistance' not in s.lower():continue
        near=' '.join(z for u,v,z in words if abs(v-y)<16*S and abs(u-x)<120*S).lower()
        if 'temperature' in near and ('normal' in near or 'junction' in near) and 'threshold' not in near:caps.append((x,y))
    if not caps or max(pg.rect)>1000:return []
    rgb=render(pg);gray=rgb.min(axis=2)
    out=[]
    for box,xs,ys in grid(gray):
        l,t,r,b=box
        if not any(l-15*S<x<r+30*S and (0<t-y<55*S or 0<y-b<56*S) for x,y in caps):continue
        if l<100 or b+45>=len(gray):continue
        calibration=calibrate(gray,words,box,xs,ys)
        if not calibration:continue
        axes,mode,counts=calibration
        u,v,m,n=axes
        for color,layer in layers(rgb[t+4:b-3,l+4:r-3]):
            path=path32(layer)
            if path is None:continue
            x,y,weak=path
            xx=u+(v-u)*(x+4)/(r-l)
            raw=n-(n-m)*(y+4)/(b-t)
            yy,changes=repair(xx,raw,(n-m)*.004,weak)
            if not xx[0]<25<xx[-1] or not .88<np.interp(25,xx,yy)<1.12:continue
            if not (min(yy)>0 and yy[-1]-yy[0]>.4 and yy[-1]>1.15):continue
            if np.abs(np.diff(yy)).sum()>1.9*(yy[-1]-yy[0]):continue
            out.append(dict(k='RDS(on)',p=pg.number+1,unit='×',box=[i/S for i in box],axes=axes,
                 logs='',method='自动识别 · 像素',fig='候选',size=[pg.rect.width,pg.rect.height],
                 points=np.c_[xx,yy].tolist(),raw=np.c_[xx,raw].tolist(),changes=changes,
                 support=round(float(1-weak.mean()),3),color=color,calibration=mode,ticks=counts,
                 note=f'待确认 · {mode} · {color}线 · 核对温度与栅压'))
    return out


def recover(doc,found):
    """Use raster recovery only if no RDS(T) path was already extracted."""
    if any(t['k']=='RDS(on)' for t in found):return []
    for pg in list(doc)[2:14]:
        text=pg.get_text().lower()
        if 'resistance' not in text or 'temperature' not in text:continue
        if 'application note' in text or 'mounting guidelines' in text:continue
        try:result=page_candidates(pg)
        except (RuntimeError,ValueError,ArithmeticError,ImportError,IndexError):continue
        if result:return result
    return []

def split_layer(rgb,direction):
    # Repeated disjoint-path extraction. Endpoints and tiny disconnected fragments are excluded.
    paths=[]
    for color,ink in layers(rgb):
        ink=ink.copy()
        for _ in range(4 if color=='黑' else 1):
            trace=path32(ink,direction)
            if trace is None:break
            x,y,weak=trace
            if (y[-1]-y[0])*direction< -0.07*len(ink):break
            # Residual grid and legend fragments can join into a false extra path.
            if color=='黑' and _>0 and weak.mean()>.10:break
            fixed,changed=repair(x,y,1.8,weak)
            paths.append((color,x,y,fixed,changed,float(1-weak.mean())))
            pos=np.arange(ink.shape[1])
            centre=np.interp(pos,x,fixed)
            ink[abs(np.arange(len(ink))[:,None]-centre)<max(6,len(ink)*.012)]=0
    return sorted(paths,key=lambda v:np.median(v[3]))

def separate(path,cfg):
    from parser import lock
    p=int(cfg['p']);a,z,m,n=map(float,cfg['axes'])
    logs=cfg['logs'];k,unit=cfg['kind'].split('|')
    from extra310 import EXTRA,validate
    extra=cfg['kind'] in EXTRA
    if extra:validate(cfg)
    elif (k,unit) not in [('RDS(on)','×'),('RDS(on)','mΩ'),('Coss','pF'),('Qoss','nC'),('Eoss','μJ'),('ZJC','×'),('ZJC','K/W'),('ZJA','×'),('ZJA','K/W')]:raise ValueError('参数或单位无效')
    if not extra and not (-273<=a<z<=1e8 and (k=='RDS(on)' or a>=0) and 0<=m<n<=1e10 and logs in ('','x','y','xy') and ('x' not in logs or a>0) and ('y' not in logs or m>0)):raise ValueError('请核对坐标范围与对数刻度')
    xy=np.array(cfg['xy'][:2],float)
    if xy.shape!=(2,2) or not ((xy>=0)&(xy<=1)).all():raise ValueError('请先标记图框左下和右上角')
    with lock,pdf.open(path) as doc:
        if not 1<=p<=len(doc):raise ValueError('页码无效')
        pg=doc[p-1];size=[pg.rect.width,pg.rect.height]
        (l,b),(r,t)=xy*size
        if r-l<30 or b-t<30:raise ValueError('请核对图框方向和宽度')
        scale=min(5,1050/max(r-l,b-t))
        pix=pg.get_pixmap(matrix=pdf.Matrix(scale,scale),clip=pdf.Rect(l,t,r,b),colorspace=pdf.csRGB)
        rgb=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,3)
    def value(f,lo,hi,axis):
        return lo*(hi/lo)**f if axis in logs else lo+f*(hi-lo)
    out=[]
    crop=rgb[5:-5,5:-5]
    direction=1 if k=='Coss' or (not extra and cfg.get('horizontal39')=='VGS') else -1
    paths=split_layer(crop,direction)
    if cfg.get('semantic39') and k in ('RDS(on)','Coss'):
        from semantic39 import projected_paths
        extra=projected_paths(crop,direction)
        for path in extra:
            prev=next((v for v in paths if v[0]==path[0]),None)
            if prev is None:paths.append(path)
            elif np.ptp(prev[1])<.9*np.ptp(path[1]):paths[paths.index(prev)]=path
    if k.startswith('Z') or len(paths)<2:
        from engine38 import tracks
        for u,v,rate in tracks(crop[::-1] if direction==1 else crop):
            x=u*(crop.shape[1]-1);y=(1-v if k=='Coss' else v)*(crop.shape[0]-1)
            if np.ptp(y)<.05*len(crop) or any(np.median(abs(y-np.interp(x,q[1],q[3])))<.018*len(crop) for q in paths):continue
            paths.append(('连续追踪',x,y,y,[],rate))
    paths.sort(key=lambda q:float(np.median(q[3])))
    for j,(color,x,y,fixed,changes,support) in enumerate(paths):
        xx=value((x+5)/(pix.width-1),a,z,'x')
        def line(yy):return np.c_[xx,value(1-(yy+5)/(pix.height-1),m,n,'y')].tolist()
        raw=line(y)
        out.append(dict(k=k,p=p,fig='分线',unit=unit,axes=[a,z,m,n],box=[l,t,r,b],size=size,logs=logs,
            note='用户 · '+str(cfg.get('note',''))[:100]+' · '+color+'线 '+str(j+1),method='框选分线',
            raw=raw,changes=changes,points=line(fixed) if cfg.get('fix',True) else raw,support=round(support,3)))
    if not out:raise ValueError('没有连续轨迹，请缩小图框或使用锚点追踪')
    return out




