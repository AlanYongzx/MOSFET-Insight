"""Compare direct output traces only. Units V, pF, nC, µJ."""
import numpy as np
import re
from curves import integrate
C,Q,E='Coss','Qoss','Eoss'
units={C:'pF',Q:'nC',E:'μJ'}

def interval(source,target):
    x,y=np.array(source['points'],float).T
    u,v=np.array(target['points'],float).T
    lo=max(x[0],u[0]);hi=min(x[-1],u[-1])
    if hi<=lo or hi-lo<.15*min(np.ptp(x),np.ptp(u)):return
    sample=np.linspace(lo,hi,21)
    grid=np.unique(np.r_[sample,x[(x>lo)&(x<hi)]])
    f=np.interp(grid,x,y);h=np.diff(grid)
    if source['k']==C:
        dq=h*(f[1:]+f[:-1])/2
        inc=dq/1000 if target['k']==Q else (grid[:-1]*dq+h*h*(f[:-1]+2*f[1:])/6)/1e6
    else:
        inc=np.diff(f)*(grid[:-1]+grid[1:])/2000
    pred=np.interp(sample,grid,np.r_[0,np.cumsum(inc)])
    actual=np.interp(sample,u,v);actual-=actual[0]
    if actual[-1]<=0:return
    return dict(test=source['k']+' → Δ'+target['k'],src=source['p'],dst=target['p'],lo=lo,hi=hi,
           unit=target['unit'],calc=pred[-1],ref=actual[-1],error=abs(pred[-1]/actual[-1]-1)*100,
           peak=max(abs(pred-actual))/actual[-1]*100,kind='curve',
           samples=np.c_[sample,pred,actual].tolist())

def analyze(data,items):
    direct={k:[] for k in units};checks=[];estimates=[]
    for s in data['series']+data['suggestions']:
        k=s['k']
        if k not in units or s.get('base') is not None or s.get('custom') or s['unit']!=units[k]:continue
        x,y=np.array(s['points'],float).T
        if len(x)<3 or min(x)<0 or min(y)<0 or not np.all(np.diff(x)>0):continue
        direct[k].append(s)
        if k==C and s in data['suggestions']:
            for target in [Q,E]:
                z=integrate(s,target)
                for pair,v in zip(z["points"],x):pair[0]=float(v)
                for key in ('check','raw','changes','support'):z.pop(key,None)
                z.update(note='候选 Coss 积分 · 仅供核对',method='候选积分',parent=data['suggestions'].index(s))
                estimates.append(z)
    for a,b in [(C,Q),(C,E),(Q,E)]:
        for s in direct[a]:
            for t in direct[b]:
                result=interval(s,t)
                if result:checks.append(result)
    for item in items:
        k=item['k']
        if k not in units or item['u']!=units[k] or not (item['vals'][1] or 0)>0:continue
        match=re.search(r'V\s*(?:DS|DD)\s*=\s*(\d+(?:\.\d+)?)\s*V',item['c'],re.I)
        if not match or re.match(r'\s*(?:to|[-~–])',item['c'][match.end():],re.I):continue
        voltage=float(match[1]);ref=item['vals'][1]
        for s in direct[k]+(direct[C] if k!=C else []):
            x,y=np.array(s['points'],float).T
            if not x[0]<=voltage<=x[-1]:continue
            val=np.interp(voltage,x,y)
            if s['k']!=k:
                if x[0]!=0 or voltage<=0:continue
                xx=np.r_[x[x<voltage],voltage]
                val=integrate({'points':np.c_[xx,np.interp(xx,x,y)]},k)['points'][-1][1]
            checks.append(dict(test=(k if s['k']==k else '∫C → '+k)+' / 典型值',kind='table',src=s['p'],dst=item['p'],
              lo=voltage if s['k']==k else 0.,hi=voltage,unit=units[k],calc=val,ref=ref,error=abs(val/ref-1)*100))
    for c in checks:c['flag']=bool(max(c['error'],c.get('peak',0))>15)
    return dict(physics=checks,estimates=estimates,outputCounts={k:len(v) for k,v in direct.items()})
