"""Additional output plot decoder. Axis fits and branches are document-local."""
import re
import numpy as np
from autoplot import scale,convert,points,joined
from parser import clean

def paths(pg):
    drawings=pg.get_drawings()
    # Some generators emit successive segments with reversed endpoints.
    for a in drawings:
        if len(a['items'])==1 and a['items'][0][0]=='l':
            _,l,r=a['items'][0]
            if l.x>r.x:a['items']=[('l',r,l)]
    for a in joined(drawings):
        q=a['rect']
        if not (85<q.width<264 and 1<q.height<305 and 3<=len(a['items'])<3000):continue
        if a['items'][0][0]=='c' and len(a['items'])>75:
            # Dense cubic splines: preserve knots and avoid excessive oversampling.
            a=dict(a,items=[('l',s[1],s[-1]) for s in a['items'] if s[0]=='c'])
        xy=points(a)
        if xy is None:continue
        x,y=xy
        if np.abs(np.diff(y)).sum()>max(16,3.8*np.ptp(y)):continue
        yield x,y

def axes(pg):
    words=[((l+r)/2,(t+b)/2,clean(s)) for l,t,r,b,s,*_ in pg.get_text('words')]
    # Superscripts are separate words on many log-log charts.
    pairs={}
    for i,(x,y,z) in enumerate(words):
        if z!='10':continue
        for j,(u,v,e) in enumerate(words):
            if 5<u-x<12 and abs(y-v)<1.6 and re.fullmatch(r'-?[0-6]',e):
                pairs[i]=j;break
    if len(pairs)>=5:
        words=[((x+words[pairs[i]][0])/2,y,str(10**int(words[pairs[i]][2]))) if i in pairs else (x,y,z)
              for i,(x,y,z) in enumerate(words) if i not in pairs.values()]
    if any(z=='10-1' for x,y,z in words):
        words=[(x,y,str(10**int(z[2:])) if re.fullmatch(r'10(?:-1|[0-6])',z) and any((abs(x-u)<5 or abs(y-v)<3) and w=='10-1' for u,v,w in words) else z) for x,y,z in words]
    digits=[]
    for x,y,s in words:
        if not re.fullmatch(r'\d{1,7}(?:\.\d+)?',s):continue
        if s=='000':
            pre=[z for u,v,z in words if 6<x-u<15 and abs(y-v)<1 and z.isdigit()]
            if pre:s=pre[-1]+s
        elif any(z=='000' and 6<u-x<15 and abs(y-v)<1 for u,v,z in words):continue
        if s=='10.1' and any(v>y and v-y<6 and 25<u-x<55 and z=='1' for u,v,z in words):
            digits.extend([(x,y+3,.1),(x-7,y-3,1.)])
        else:digits.append((x,y,float(s)))
    if len(digits)>900:return
    seen=[]
    for l,b,start in sorted(digits):
        if b<100 or l<42 or start>1:continue
        if any(abs(u-l)<20 and abs(v-b)<4 for u,v in seen):continue
        tx=[]
        for x,y,n in sorted(digits):
            if not (l<=x<l+255 and abs(b-y)<2):continue
            if tx and (n<=tx[-1][1] or x-tx[-1][0]>101):break
            tx.append((x,n))
        xt=scale(tx)
        if not xt:continue
        r=tx[-1][0]
        if r-l<65:continue
        for side in ['left','right']:
            ty=[]
            for x,y,n in sorted(digits,key=lambda a:-a[1]):
                if not (b-277<y<b-2 and (l-25<x<l-1 if side=='left' else r+2<x<r+18)):continue
                if not ty and b-y>42:break
                if ty and (n<=ty[-1][1] or -y-ty[-1][0]>82):break
                ty.append((-y,n))
            yt=scale(ty)
            if not yt:continue
            top,bot=-ty[-1][0],-ty[0][0]
            if yt[2] and b-bot>20:bot=b-5
            text=''.join(z for x,y,z in words if l-48<x<min(r+64,l+251) and top-48<y<b+24).lower()
            kinds=[]
            if side=='left' and 'coss' in text and 'pf' in text:kinds.append('Coss')
            if ('eoss' in text or 'storedenergy' in text) and ('μj' in text or 'µj' in text) and (side=='right')==('pf' in text):kinds.append('Eoss')
            if ('qoss' in text or 'outputcharge' in text) and 'nc' in text and side=='left':kinds.append('Qoss')
            for k in kinds:
                seen.append((l,b))
                yield k,xt,yt,l,r,top,bot,side,text

def extra(pg,missing):
    lines=None
    for k,xt,yt,l,r,t,b,side,text in axes(pg):
        if k not in missing:continue
        if lines is None:lines=list(paths(pg))
        choices=[]
        for x,y in lines:
            if not (l-6<x[0]<l+12 and r-20<x[-1]<min(l+250,r+75) and min(y)>t-65 and max(y)<b+5):continue
            if k=='Coss' and (y[-1]<y[0]-1 or np.ptp(y)<.7):continue
            if k!='Coss' and (y[-1]>y[0]-8 or y[0]<b-6):continue
            choices.append((float(np.interp(x[0]+.88*np.ptp(x),x,y)),x,y))
        choices.sort(key=lambda z:z[0])
        if k=='Coss' and len(choices)==3:_,x,y=choices[1]
        elif k=='Coss' and len(choices)==2 and xt[2] and yt[2] and 'crss' in text and 'ciss' in text and np.ptp(choices[0][2])>45 and choices[1][0]>choices[0][0]+15:
            _,x,y=choices[0]
        elif len(choices)==1 and (k!='Coss' or 'eoss' in text):_,x,y=choices[0]
        else:continue
        xx=convert(xt,x);yy=convert(yt,-y)
        if xx[-1]<=0 or yy.max()<=0 or np.min(yy)<-.02*yy.max():continue
        if not xt[2] and abs(xx[0])<.003*xx[-1]:xx[0]=0
        if xx[0]<0 or np.min(np.diff(xx))<=0:continue
        if k=='Coss':
            if min(yy)<=0 or max(yy)>1e7 or yy[-1]>=yy[0]:continue
        else:
            if np.min(np.diff(yy))<-.015*max(yy):continue
            if xx[0]==0 and yy[0]<.015*yy.max():yy[0]=0
        right=max(r,float(x[-1]));top=min(t,float(y.min()))
        values=[float(convert(xt,l)),float(convert(xt,right)),float(convert(yt,-b)),float(convert(yt,-top))]
        yield dict(k=k,p=pg.number+1,unit={'Coss':'pF','Qoss':'nC','Eoss':'μJ'}[k],axes=values,
          box=[l,top,right,b],size=list(pg.rect)[2:],logs=('x' if xt[2] else '')+('y' if yt[2] else ''),
          method='自动识别 · 输出特性',fig='候选',points=np.c_[xx,np.maximum(yy,0)].tolist(),
          note='待确认 · '+('右轴' if side=='right' else '左轴')+' · 核对单位与工况')

def recover33(doc,found):
    missing={'Coss','Eoss','Qoss'}-{s['k'] for s in found}
    result=[]
    for pg in list(doc)[:18]:
        text=''.join(pg.get_text().lower().split())
        if not any(k.lower() in text for k in missing) and 'storedenergy' not in text and 'outputcharge' not in text:continue
        try:
            for s in extra(pg,missing):
                result.append(s);missing.discard(s['k'])
        except (ValueError,TypeError,IndexError,ArithmeticError,RuntimeError):continue
    if 'Coss' in missing:
        for pg in list(doc)[3:12]:
            text=pg.get_text().lower()
            if 'capacitance' not in text or 'coss' in text or 'characteristics' not in text:continue
            try:
                line=bitmap_cap(pg)
                if line:result.append(line);break
            except (ValueError,TypeError,IndexError,ArithmeticError,RuntimeError,ImportError):continue
    return result

def bitmap_cap(pg):
    """Only accept three separated branches and independently readable ticks."""
    from raster32 import render,grid,ticks,split_layer,S
    words=[((l+r)*S/2,(t+b)*S/2) for l,t,r,b,s,*_ in pg.get_text('words') if s.lower().startswith('capacitance')]
    if not words or max(pg.rect)>1000:return
    rgb=render(pg);gray=rgb.min(2)
    for box,xs,ys in grid(gray):
        l,t,r,b=box
        if not any(l-40<x<r+40 and 0<t-y<200 for x,y in words):continue
        tx,ty=ticks(gray,box,xs,ys)
        xt=scale(tx);yt=scale([(-y,n) for y,n in ty])
        if not xt or not yt or min(len(tx),len(ty))<3:continue
        if xt[2] or yt[2] or max(n for _,n in ty)<120:continue
        a,z=convert(xt,l),convert(xt,r)
        m,n=convert(yt,-b),convert(yt,-t)
        if abs(a)>.02*z or abs(m)>.03*n or not 5<z<2000:continue
        paths=split_layer(rgb[t+5:b-4,l+5:r-4],1)
        if len(paths)!=3:continue
        paths.sort(key=lambda s:np.interp(.8*(r-l),s[1],s[3]))
        color,x,y,fixed,flags,support=paths[1]
        if x[0]>.08*(r-l) or x[-1]<.9*(r-l) or fixed[-1]-fixed[0]<10:continue
        xx=(x+5)*z/(r-l)
        def line(v):return np.c_[xx,n*(1-(v+5)/(b-t))].tolist()
        return dict(k='Coss',unit='pF',p=pg.number+1,fig='候选',method='自动识别 · 电容像素',
             note='待确认 · 三分支 · 核对 pF 与 V',calibration='OCR',support=support,changes=flags,
             box=[i/S for i in box],size=list(pg.rect)[2:],axes=[0,float(z),0,float(n)],logs='',points=line(fixed),raw=line(y))

