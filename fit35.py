"""Constrained capacitance recalibration. No tabulated values used for fitting."""
import numpy as np
from scipy.optimize import lsq_linear
from rebuild34 import integrate,rebuild
import re

def integral(x,y,u,k):
    h=np.diff(x);s=np.diff(y)/h
    def piece(r,c,m,v):
        q=r*(c+r*m/2)
        return q/1000 if k=='Qoss' else (v*q+r*r*(c/2+r*m/3))/1e6
    pre=np.r_[0,np.cumsum(piece(h,y[:-1],s,x[:-1]))]
    j=np.clip(np.searchsorted(x,u)-1,0,len(h)-1)
    return pre[j]+piece(u-x[j],y[j],s[j],x[j])

def fit(src,data,items):
    x,y=np.array(src['points'],float).T
    if len(x)<5 or np.any(np.diff(x)<=0) or min(y)<=0:raise ValueError('无有效电容曲线')
    refs=[];excluded=[]
    for k in ('Qoss','Eoss'):
        raw=[s for s in data['series']+data['suggestions'] if s['k']==k and s.get('base') is None and not s.get('custom')]
        if len(raw)!=1:
            if len(raw)>1:excluded.append(k+' 多分支')
            continue
        a,b=np.array(raw[0]['points']).T
        l=max(x[0],a[0]);r=min(x[-1],a[-1])
        if r-l<.2*np.ptp(x) or np.any(np.diff(a)<=0):continue
        u=np.linspace(l,r,21)
        z=np.interp(u,a,b);z-=z[0]
        if z[-1]<=0:continue
        v=integral(x,y,u,k);v-=v[0]
        if max(abs(z-v))/z[-1]>.35:
            excluded.append(k+' 原始偏差超过 35%，排除');continue
        refs.append((k,u,z))
    if not refs or src.get('custom'):return dict(available=False,excluded=excluded)
    t=np.log1p(x/max(.1,x[-1]*.01));t=(t-t[0])/np.ptp(t)
    models=[('全段倍率',np.ones((len(x),1))),('对数电压双端',np.c_[1-t,t]),
            ('三段线性权重',np.c_[np.maximum(1-2*t,0),1-np.abs(1-2*t),np.maximum(2*t-1,0)])]
    candidates=[]
    for label,B in models:
        parts=[];targets=[];validation=[]
        for k,u,z in refs:
            mat=np.array([integral(x,y*b,u,k) for b in B.T]).T
            mat=(mat-mat[0])/z[-1];target=z/z[-1]
            parts.append(mat[1:14]);targets.append(target[1:14])
            validation.append((mat[14:],target[14:]))
        # Penalise departure from the digitised capacitance uniformly on log V.
        basis=np.array([np.interp(np.linspace(0,1,13),t,b) for b in B.T]).T
        coef=lsq_linear(np.vstack([*parts,.45*basis]),np.concatenate([*targets,np.full(13,.45)]),bounds=(.85,1.15)).x
        error=lambda c:float(np.mean([np.mean(abs(mat@c-z)) for mat,z in validation])*100)
        candidates.append(dict(model=label,before=error(np.ones(len(coef))),after=error(coef),coeff=coef.tolist(),y=y*(B@coef)))
    best=min(candidates,key=lambda c:c['after']+.05*len(c['coeff']))
    # Validation is for choosing the model. The separate table check is never used here.
    use=best['after']+.05<best['before']
    out=best['y'] if use else y
    tests=[]
    for a in items:
        k=a['k'];v=a['vals'][1]
        if k not in ('Coss','Qoss','Eoss') or not v or v<=0 or a.get('original'):continue
        m=re.search(r'V\s*DS\s*=\s*(\d+(?:\.\d+)?)\s*V',a['c'],re.I)
        if not m or re.match(r'\s*(?:to|[-~–])',a['c'][m.end():],re.I):continue
        voltage=float(m.group(1))
        if not x[0]<voltage<=x[-1]:continue
        def value(curve):
            if k=='Coss':return float(np.interp(voltage,x,curve))
            xx,yy=rebuild(np.c_[x,curve])[0][1]
            return float(integral(xx,yy,voltage,k))
        tests.append(dict(k=k,p=a['p'],v=voltage,ref=v,before=value(y),after=value(out)))
    for c in candidates:c.pop('y')
    return dict(available=True,used=bool(use),model=best['model'] if use else '保留原图',candidates=candidates,
       tests=tests,refs=[k for k,u,z in refs],excluded=excluded,points=np.c_[x,out].tolist())

