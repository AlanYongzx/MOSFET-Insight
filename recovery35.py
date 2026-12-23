"""Additional output plot candidates. No electrical values inferred from a model number."""
import numpy as np
from scipy import ndimage as ndi
from output33 import axes,paths,convert
from raster32 import ticks,grid,render,S,runs

def line(pg,box,axes,logs,x,y,how):
    return dict(k='Coss',unit='pF',p=pg.number+1,fig='候选',method='自动识别 · '+how,
      note='待确认 · 核对中间支路、刻度及单位',box=box,axes=list(map(float,axes)),logs=logs,
      points=np.c_[x,y].tolist(),size=list(pg.rect)[2:])

def paired(pg):
    for k,xt,yt,l,r,t,b,side,text in axes(pg):
        if k!='Coss' or not yt[2] or xt[2] or not ('ciss' in text and 'crss' in text):continue
        lines=[]
        for x,y in paths(pg):
            if l-3<x[0]<l+6 and r-5<x[-1]<r+46 and min(y)>t-8 and max(y)<b+3 and y[-1]>y[0]+3:
                lines.append((np.interp(l+.75*(r-l),x,y),x,y))
        if len(lines)!=2:continue
        lines.sort(key=lambda t:t[0])
        if lines[1][0]-lines[0][0]<12:continue
        _,x,y=lines[0]
        mask=x<=r+.5;x=x[mask];y=y[mask]
        xx=convert(xt,x);yy=convert(yt,-y)
        if xx[0]<-.01*xx[-1] or xx[-1]<=0 or yy[-1]>=yy[0]:continue
        if xx[0]<0:
            keep=xx>=0;xx=xx[keep];yy=yy[keep]
        if len(xx)<5:continue
        return line(pg,[l,t,r,b],[convert(xt,l),convert(xt,r),convert(yt,-b),convert(yt,-t)],'y',xx,yy,'双降支路')

def slope(data,origin,end):
    valid=[((x-origin)/(end-origin),v) for x,v in data if v>0 and abs(x-origin)>12]
    if len(valid)<3:return
    best=[]
    for p,v in valid:
        if p<=0:continue
        group=[b/a for a,b in valid if a>0 and abs(b/(v/p)-a)<.012]
        if len(group)>len(best):best=group
    if len(best)>=3:return float(np.median(best))

def branches(ink):
    # Reject long straight grid lines. Retain the three visible branches at
    # the same abscissa and drop columns interrupted by captions.
    dark=ink<165
    for axis in (0,1):
        m=ndi.maximum_filter1d(ink<165,3,axis=axis)
        span=int(dark.shape[axis]*.68)
        m=ndi.minimum_filter1d(m,span,axis=axis,mode='constant')
        m=ndi.maximum_filter1d(m,span,axis=axis)
        dark=dark&~m
    h,w=ink.shape;out=[]
    for i in range(5,w-6,2):
        bars=[(a+b-1)/2 for a,b in runs(dark[:,i]) if b-a<=14 and a>3 and b<h-3]
        if len(bars)==3 and min(np.diff(bars))>5:out.append((i,bars[1]))
    if len(out)<w*.085:return
    x,y=np.array(out).T
    mid=ndi.median_filter(y,5,mode='nearest')
    ok=abs(mid-y)<4;x=x[ok];y=y[ok]
    if len(x)<30 or x[0]>w*.095 or x[-1]<.73*w or max(np.diff(x))>.22*w:return
    if y[-1]-y[0]<20 or np.max(np.maximum.accumulate(y)-y)>.045*h:return
    return x,y

def raster(pg):
    caps=[(x*S,y*S) for x,y,_,_,s,*_ in pg.get_text('words') if s.lower().startswith('capacitance')]
    if not caps or max(pg.rect)>1000:return
    g=render(pg).min(2)
    for box,xs,ys in grid(g):
        l,t,r,b=box
        if not any(l-45<u<r+45 and 0<t-v<55*S for u,v in caps):continue
        if len(xs)>20 or len(ys)>20:continue
        tx,ty=ticks(g,box,xs,ys)
        X=slope(tx,l,r);Y=slope(ty,b,t)
        if not X or not Y or Y<100 or X<4:continue
        result=branches(g[t:b+1,l:r+1])
        if result is None:continue
        x,y=result
        return line(pg,[v/S for v in box],[0,X,0,Y],'',x*X/(r-l),Y*(1-y/(b-t)),'栅格三支路')

def recover35(doc,found):
    if any(s['k']=='Coss' for s in found):return []
    for pg in list(doc)[2:14]:
        text=''.join(pg.get_text().lower().split())
        if 'capacitance' not in text:continue
        try:
            s=paired(pg) if 'coss' in text else raster(pg)
            if s:return [s]
        except (ValueError,TypeError,RuntimeError,ImportError,ArithmeticError,IndexError):continue
    return []
