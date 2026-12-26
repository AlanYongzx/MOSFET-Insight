"""One ideal half bridge, first transition with fixed Thevenin source.
V, A, pF, uH, ns. Work in nJ and charge in nC.
"""
import numpy as np
from scipy.optimize import brentq
from rebuild34 import rebuild
nodes,weights=np.polynomial.legendre.leggauss(8)
theta=(nodes+1)*np.pi/4
frac=np.sin(theta)**2
w=weights*np.pi/4*np.sin(2*theta)

def solve(x,y,bus,drive,current,L,dead,cp,N,fall=False,detail=True):
    # x here is the device Vds grid. u always increases from 0 to bus.
    # Reverse both source and current coordinates for a falling switch node.
    src=bus-drive if fall else drive
    i0=-current if fall else current
    if i0<=0:raise ValueError('初始电流方向不符。上升沿填正电流，下降沿填负电流。')
    if bus>x[-1]:raise ValueError('母线电压超出 Coss 原图范围，不执行高压外推')
    if x[0]!=0:raise ValueError('低压段不完整')
    def capacitance(u):
        return (N*(np.interp(u,x,y)+np.interp(bus-u,x,y))+cp)*.001
    def grid(end):
        # Split at every capacitance kink. Extra knots resolve timing close to a rail.
        a=np.unique(np.r_[x,bus-x,src,end*np.sin(np.linspace(0,np.pi/2,101))**2])
        a=a[(a>bus*1e-11)&(a<end-bus*1e-11)]
        return np.r_[0.,a,end]
    def prepare(u):
        h=np.diff(u);z=u[:-1];c=capacitance(u)
        k=np.diff(c)/h
        def segment(t):
            r=t-z[:,None]
            return r*((src-z)[:,None]*c[:-1,None]+r*((k*(src-z)-c[:-1])[:,None]/2-r*k[:,None]/3))
        work=np.r_[0.,np.cumsum(segment(u[1:,None])[:,0])]
        points=z[:,None]+h[:,None]*frac
        weighted=h[:,None]*w*capacitance(points)
        return work,work[:-1,None]+segment(points),weighted,np.r_[0.,np.cumsum(h*(c[:-1]+c[1:])/2)]
    u=grid(bus);work,mid,weight,q=prepare(u)
    scale=.002/L
    need=q[-1]
    def duration(amps):return float(np.sum(weight/np.sqrt(np.maximum(amps*amps+scale*mid,1e-28))))
    minimum=None
    if detail:
        low=np.sqrt(max(0.,-scale*work[-1]));high=low+need/dead+1
        if duration(low)<=dead:minimum=low
        else:
            for _ in range(44):
                center=(low+high)/2
                if duration(center)<=dead:high=center
                else:low=center
            minimum=high
    peak=i0*i0+scale*work[-1]
    reaches=peak>=-1e-12*max(i0*i0,1e-10)
    if not reaches:
        j=int(np.flatnonzero(i0*i0+scale*work<0)[0])-1
        c0,c1=capacitance(u[j:j+2]);k=(c1-c0)/(u[j+1]-u[j])
        def energy(v):
            r=v-u[j];a=src-u[j]
            return i0*i0+scale*(work[j]+r*(a*c0+r*((a*k-c0)/2-r*k/3)))
        turn=brentq(energy,u[j],u[j+1],xtol=1e-15)
        u=grid(turn);work,mid,weight,q=prepare(u)
    amps=np.sqrt(np.maximum(i0*i0+scale*work,0))
    if not reaches:amps[-1]=0.
    ts=np.r_[0.,np.cumsum(np.sum(weight/np.sqrt(np.maximum(i0*i0+scale*mid,1e-28)),axis=1))]
    hit=ts[-1] if reaches else None
    hold=hit+1000*L*amps[-1]/(bus-src) if reaches and src<bus else None
    stop=ts[-1];status='未到轨'
    if reaches and dead>=hit:
        status='已到轨并保持' if hold is None or dead<hold else '钳位已结束'
    elif not reaches and dead>=stop:status='电流过零，换流中止'
    if dead<=stop:
        endV=bus-np.interp(dead,ts,u)
    elif status=='已到轨并保持':endV=0.
    else:endV=None
    if reaches and dead>hit:
        last=min(dead,hold) if hold is not None else dead
        if last>hit:
            ts=np.r_[ts,last];u=np.r_[u,bus];amps=np.r_[amps,max(0.,amps[-1]+(src-bus)*(last-hit)/1000/L)]
    trace=[]
    if detail:
        indices=np.unique(np.linspace(0,len(ts)-1,min(len(ts),600)).astype(int))
        trace=np.c_[ts,bus-u if fall else u,-amps if fall else amps,bus-u][indices].tolist()
    return dict(peakCurrent=float(max(amps)/N),hit=hit,hold=hold,turn=None if reaches else stop,status=status,required=need,
                minArrival=minimum,residual=endV,progress=float(u[-1]),trace=trace)

def simulate(s,o):
    def val(k,lo,hi):
        v=float(o[k])
        if not lo<=v<=hi:raise ValueError('参数超出范围，请检查 '+k)
        return v
    direction=o['direction']
    if direction not in ('rise','fall'):raise ValueError('请选择换流方向')
    count=val('N',1,100)
    if count!=int(count):raise ValueError('并联数必须为整数')
    args=(val('bus',.01,10000),val('drive',-20000,20000),val('current',-10000,10000),
          val('L',.001,100000),val('dead',.01,1e6),val('cp',0,1e7),count,direction=='fall')
    if abs(args[2])<1e-5:raise ValueError('请填写非零初始电流')
    variants,meta=rebuild(s['points'])
    if args[0]<=meta['gap']:raise ValueError('母线必须高于原图首个有效电压，不能全段外推')
    if meta['gap'] and o.get('estimate') is not True:raise ValueError('缺少低压段，需明确启用重建')
    main=solve(*variants[1],*args)
    main['scenarios']=[]
    if meta['gap']:
        for j in (0,1,2):
            r=solve(*variants[j],*args,detail=False)
            main['scenarios'].append({k:r[k] for k in ('required','hit','hold','status')})
    return main

