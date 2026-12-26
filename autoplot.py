"""Locate plots by axis text, fit scales to ticks and decode PDF paths.
Unverified series are suggestions only, never automatic design inputs.
"""
import re,math
import numpy as np
from parser import clean
from itertools import groupby

def scale(pairs,allow_two=False):
    pairs=sorted(pairs)
    if len(pairs)<(2 if allow_two else 3):return
    xy=np.array(pairs,float)
    x,v=xy.T
    if np.ptp(x)<48:return
    exp=all(100<=a<=109 for a in v) and abs(v[1]-v[0])==1
    if exp:v=10**(v-100)
    for log in ([True] if exp else [False,True]):
        if log and min(v)<=0:continue
        y=np.log10(v) if log else v
        if not np.all(np.diff(y)>0):continue
        k,b=np.polyfit(y,x,1)
        if k<=0 or max(abs(k*y+b-x))>2.65:continue
        return float(k),float(b),log

def convert(f,x):
    k,b,log=f
    a=(x-b)/k
    return 10**np.clip(a,-12,12) if log else a

def points(a):
    pts=[]
    for item in a['items']:
        if item[0]=='l':pts.extend([tuple(item[1]),tuple(item[2])])
        if item[0]=='c':
            z=np.array([list(v) for v in item[1:]])
            for u in np.linspace(0,1,25):
                v=1-u;pts.append([v**3,3*u*v*v,3*u*u*v,u**3]@z)
    if len(pts)<5:return
    arr=np.array(pts)
    if not np.isfinite(arr).all():return
    # Outlined traces have a return edge.
    if abs(arr[0,0]-arr[-1,0])<10:
        j=int(np.argmax(abs(arr[:,0]-arr[0,0])))
        arr=arr[:j+1]
    if arr[-1,0]<arr[0,0]:arr=arr[::-1]
    if (np.diff(arr[:,0])<-.3).sum()>2:return
    x,ix=np.unique(arr[:,0],return_index=True)
    if len(x)<5 or len(x)>1800 or np.ptp(x)<68:return
    return x,arr[ix,1]

def joined(paths):
    # Some PDFs stroke every single segment individually.
    run=[]
    for a in paths+[None]:
        line=a and len(a['items'])==1 and a['items'][0][0]=='l' and a['width']
        if run and (not line or a['width']!=last['width'] or a['color']!=last['color'] or abs(run[-1][2]-a['items'][0][1])>.35):
            if len(run)>4:yield dict(last,items=run,rect=rect)
            run=[]
        if line:
            if not run:rect=type(a['rect'])(a['rect'])
            else:rect=rect | a['rect']
            run.append(a['items'][0]);last=a
        elif a:yield a

def detect(pg):
    words=[((l+r)/2,(t+b)/2,clean(s)) for l,t,r,b,s,*_ in pg.get_text('words')]
    digits=[]
    for x,y,s in words:
        if not re.fullmatch(r'-?\d+(?:\.\d+)?',s):continue
        if any(z=='-' and 1<u*-1+x<9 and abs(v-y)<2 for u,v,z in words):s='-'+s
        if s.startswith('--'):s=s[1:]
        if len(s)<10:digits.append((x,y,float(s)))
    if len(digits)<6 or len(digits)>900:return []
    candidates=[];drawings=None
    for l,base,start in sorted(digits,key=lambda w:w[1]):
        if base<115 or l<42:continue
        if any(abs(y-base)<2 and 3<l-x<60 for x,y,v in digits):continue
        ticks=[]
        for x,y,n in sorted(digits):
            if x<l-.2 or x>l+250 or abs(y-base)>2:continue
            if ticks and (x-ticks[-1][0]>100 or n<=ticks[-1][1] or n>10000):break
            ticks.append((x,n))
        if len(ticks)<2:continue
        xt=scale(ticks,True)
        if not xt:continue
        right=ticks[-1][0]
        if len(ticks)==2 and not xt[2]:continue
        yy=[]
        for x,y,n in sorted(digits,key=lambda p:-p[1]):
            if not (l-25<x<l-1 and base-276<y<base-3 and n>=0):continue
            if not yy and base-y>18:break
            if yy and (n<=yy[-1][1] or -y-yy[-1][0]>80):break
            yy.append((-y,n))
        yt=scale(yy)
        if not yt:continue
        bottom=-yy[0][0];top=-yy[-1][0]
        region=' '.join(s for x,y,s in words if l-49<x<min(l+236,right+85) and top-65<y<base+33)
        simple=re.sub(r'[^a-z0-9]','',region.lower())
        if start<0 and ('resistance' in simple or 'rdson' in simple) and ('norm' in simple or 'mΩ' in region):
            kind='RDS(on)'
        elif start>=0 and 'coss' in simple and ('ciss' in simple or 'crss' in simple) and re.search(r'[pn]F',region,re.I):
            kind='Coss'
        elif start>=0 and ('eoss' in simple or 'capacitancestoredenergy' in simple) and 'μJ' in region and not yt[2] and not xt[2]:
            kind='Eoss'
        elif start>=0 and 'qoss' in simple and 'nC' in region:kind='Qoss'
        else:continue
        if drawings is None:drawings=list(joined(pg.get_drawings()))
        paths=[]
        for a in drawings:
            r=a['rect']
            if not (68<=r.width<=255 and 3<r.height<280 and l-6<r.x0<l+32 and right-45<r.x1<min(l+245,right+85)
                    and top-48<r.y0 and r.y1<=bottom+4 and 2<=len(a['items'])<700):continue
            pts=points(a)
            if pts is None:continue
            x,y=pts
            if x[0]<l-6 or y.max()>bottom+5:continue
            dy=y[-1]-y[0]
            if (kind=='Coss' and dy<3) or (kind!='Coss' and dy>-4):continue
            if np.abs(np.diff(y)).sum()>max(16,abs(dy)*1.6):continue
            c=a.get('color') or ()
            paths.append((float(np.interp(x[0]+.88*np.ptp(x),x,y) if kind=="Coss" else np.median(y)),x,y,c))
        if not paths:continue
        paths.sort(key=lambda t:t[0])
        if kind=='Coss':
            green=[p for p in paths if len(p[3])==3 and p[3][1]>.6 and p[3][0]<.3 and p[3][2]<.3]
            if len(green)==1:paths=green
            elif len(paths)==3:paths=paths[1:2]
            elif len(paths)==2 and paths[1][0]-paths[0][0]>25 and paths[0][0]>top+10:
                # A missing flat Ciss is common, but without a legend the pair is ambiguous.
                continue
            else:continue
        elif len(paths)>4:continue
        for index,(_,x,y,color) in enumerate(paths):
            xx=convert(xt,x);val=convert(yt,-y)
            unit={'RDS(on)':'mΩ' if 'mΩ' in region and 'norm' not in simple else '×','Coss':'pF','Eoss':'μJ','Qoss':'nC'}[kind]
            factor=1000 if kind=='Coss' and 'nF' in region else 1
            if kind!='RDS(on)' and min(xx)<-1:continue
            if kind!='RDS(on)' and xx[0]<0:xx[0]=0
            if min(np.diff(xx))<=0:continue
            if kind=='RDS(on)':
                if not xx[0]<=25<xx[-1] or xx[-1]>275 or min(val)<=0:continue
                if unit=='×' and (val[-1]<1.13 or not .85<np.interp(25,xx,val)<1.15):continue
            if kind=='Coss' and not (min(val)>0 and max(val)*factor<1e7):continue
            if min(val)<-.03*max(val):continue
            if kind=='RDS(on)' and unit=='×' and val[-1]-val[0]<.35:continue
            rr=max(right,float(max(x)));tt=min(top,float(min(y)))
            axes=[float(convert(xt,l)),float(convert(xt,rr)),float(convert(yt,-bottom)*factor),float(convert(yt,-tt)*factor)]
            note='待确认 · '+('壳温 TC' if re.search(r'Case\s+Temperature',region,re.I) else '请核对坐标与测试条件')
            if color and len(color)==3 and max(color)-min(color)>.45:note+=' · '+['红','绿','蓝'][color.index(max(color))]+'线'
            if len(paths)>1:note+=f' · 分支 {index+1}/{len(paths)}'
            candidates.append(dict(k=kind,p=pg.number+1,unit=unit,box=[l,tt,rr,bottom],axes=axes,
                 logs=('x' if xt[2] else '')+('y' if yt[2] else ''),method='自动识别 · 矢量',fig='候选',
                 size=[pg.rect.width,pg.rect.height],points=np.c_[xx,np.maximum(val,0)*factor].tolist(),note=note))
    return candidates

def verify(found,items):
    for s in found:
        xx,yy=np.asarray(s['points']).T
        x=ref=None
        if s['k']=='RDS(on)' and s['unit']=='×':
            x,ref=25.,1.
        elif s['k']=='Coss':
            for t in items:
                if t['k']!='Coss' or not t['vals'][1]:continue
                match=re.search(r'V(?:DS|DD)\s*=\s*(\d+(?:\.\d+)?)\s*V',t['c'],re.I)
                if match and not re.match(r'\s*(?:to|[-~–])',t['c'][match.end():],re.I):
                    x,ref=float(match[1]),t['vals'][1];break
        if ref and xx[0]<=x<=xx[-1]:
            val=float(np.interp(x,xx,yy))
            s['check']=dict(x=x,ref=ref,value=val,error=abs(val/ref-1)*100)
    return found

def scan(doc):
    found=[];pages=[]
    for pg in list(doc)[:18]:
        text=clean(pg.get_text())
        if not re.search(r'fig(?:ure)?\.?\s*\d|diagram\s*\d|normalized|typical characteristics|capacitance characteristics',text,re.I):continue
        keys=[]
        for k,pat in [('RDS(on)',r'on[-\s](?:state\s+)?resistance|RDS\(on\)'),('Coss',r'Coss|capacitances?'),('Eoss',r'Eoss|stored energy'),('Qoss',r'Qoss|output charge')]:
            if re.search(pat,text,re.I):keys.append(k)
        if not keys:continue
        pages.append([pg.number+1,keys])
        try:found.extend(detect(pg))
        except (ValueError,TypeError,IndexError,ArithmeticError,RuntimeError):continue
    return found,pages

