"""Bounded local Coss extrapolation and non-destructive diagnostics."""
import numpy as np
import re

def integrate(x,y):
    h=np.diff(x);q=h*(y[:-1]+y[1:])/2
    return float(q.sum()/1000),float((x[:-1]*q+h*h*(y[:-1]+2*y[1:])/6).sum()/1e6)

def rebuild(points):
    x,y=np.asarray(points,float).T
    if len(x)<3 or not (np.all(np.isfinite([x,y])) and x[0]>=0 and np.all(np.diff(x)>0) and min(y)>0):
        raise ValueError('原图电压需递增且电容为正，请重新标定')
    g=x[0]
    if g==0:return [(x,y)]*3,dict(mode='原图从零开始',gap=0.,ratio=0.,q=0.,e=0.,qRange=[0.,0.],fit=None,points=[])
    if g>.1*x[-1]:raise ValueError('缺口超过原图最高电压的 10%，请补充低压数据')
    # Fit anchored log ratios on a local physical-voltage window. A robust loss
    # limits isolated deviations. Never change measured knots or use table targets.
    end=min(x[-1],g+max(.5,2*g,.005*x[-1],x[min(4,len(x)-1)]-g))
    u=np.linspace(g,end,21)[1:]
    z=np.log(np.interp(u,x,y)/y[0])
    shifts=np.geomspace(max(.1,g*.25),max(10.,end*4),36)
    powers=np.linspace(0,1.2,61)
    basis=np.log((g+shifts[:,None])/(u+shifts[:,None]))
    residual=basis[:,None,:]*powers[None,:,None]-z
    cost=np.mean(np.hypot(residual,.04)-.04,axis=2)+.0002*(powers-.5)**2
    i,j=np.unravel_index(cost.argmin(),cost.shape)
    b,m=shifts[i],powers[j]
    v=np.linspace(0,g,65)
    factor=((g+b)/(v+b))**m
    nominal=np.minimum(3.,factor)
    upper=np.maximum(nominal,np.minimum(3.,((g+.5*b)/(v+.5*b))**min(1.5,m+.25)))
    variants=[];qvals=[]
    for f in (np.ones_like(v),nominal,upper):
        low=f*y[0]
        variants.append((np.r_[v[:-1],x],np.r_[low[:-1],y]))
        q,e=integrate(v,low);qvals.append(q)
        if f is nominal:
            meta=dict(mode='局部移位幂律',gap=g,ratio=g/x[-1],q=q,e=e,offset=b,power=m,
                capped=bool(max(factor)>3),fit=float(np.median(abs(np.exp(residual[i,j])-1))*100),
                points=np.c_[v,low,f*0+y[0],upper*y[0]].tolist())
    meta['qRange']=[qvals[0],qvals[-1]]
    return variants,meta

def diagnose(s,checks,items=()):
    variants,meta=rebuild(s['points'])
    x,y=np.asarray(s['points']).T
    issues=[]
    def add(level,code,title,advice):
        issues.append(dict(level=level,code=code,title=title,advice=advice))
    if meta['gap']:
        add('提示','gap','低压段缺失','补段只用于本页仿真，请检查三种假设的换流时间。')
        if meta['ratio']>.01 or meta['fit']>8 or meta['capped']:
            add('复核','fit','外推约束较弱','缺口较宽、局部残差偏大或达到倍率上限，建议补测低压点。')
    # Detect isolated spikes in log C without forcing monotonicity at a knee.
    log=np.log(y);h=np.diff(x);d=np.diff(log)
    spikes=np.flatnonzero((d[:-1]*d[1:]<0)&(np.minimum(abs(d[:-1]),abs(d[1:]))>.18))+1
    if len(spikes):add('复核','spike',f'检测到 {len(spikes)} 处局部突变',f'先核对 {x[spikes[0]]:.4g} V 附近的图例、格线和分支。')
    if max(y/np.minimum.accumulate(y))>1.35:
        add('复核','rise','局部电容明显回升','请核对是否有串线或真实非单调区，保留原始点。')
    if np.max(h/(x[1:]+.01*x[-1]))>.55:
        add('提示','sparse','电压采样较稀','低压陡变段的线性插值会影响积分，请检查原图。')
    references=[]
    if meta['gap']:
        a,b=variants[1]
        for item in items:
            if item['k']!='Qoss' or item['u']!='nC' or not (item['vals'][1] or 0)>0:continue
            match=re.search(r'V\s*DS\s*=\s*(\d+(?:\.\d+)?)\s*V',item['c'],re.I)
            if not match or re.match(r'\s*(?:to|[-~–])',item['c'][match.end():],re.I):continue
            V=float(match[1])
            if not meta['gap']<V<=a[-1]:continue
            u=np.r_[a[a<V],V];value=integrate(u,np.interp(u,a,b))[0];ref=item['vals'][1]
            err=abs(value/ref-1)*100
            references.append(dict(voltage=V,calc=value,ref=ref,error=err,page=item['p']))
            if err>15:
                add('复核','reconstructed',f'重建后 Qoss 与表格偏差 {err:.1f}%',f'请核对第 {item["p"]} 页的电荷单位、测试条件与低压采样。')
    for c in checks:
        if not c['flag'] or c['src']!=s['p'] or 'Coss' not in c['test'] and '∫C' not in c['test']:continue
        err=max(c['error'],c.get('peak',0))
        ratio=c['calc']/c['ref']
        clue='检查纵轴倍率、单位或双轴。' if any(.8<ratio/k<1.2 for k in (.001,.01,.1,10,100,1000)) else '检查 Ciss / Crss 分支、图例和坐标。'
        if '∫C' in c['test']:clue='检查 0 V 附近的采样、测试频率和偏压。'
        add('复核','reference',f"{c['test']} 偏差 {err:.1f}%",f"第 {c['src']}、{c['dst']} 页。{clue} 可能存在工况差异。")
    return dict(meta=meta,references=references,issues=issues,review=any(a['level']=='复核' for a in issues),
                page=s['p'],limit=float(x[-1]),method=s['method'],note=s['note'])

def sources(data):
    return [s for s in data['series']+data['suggestions'] if s['k']=='Coss' and s['unit']=='pF']

def describe(data,items=()):
    out=[]
    for s in sources(data):
        try:out.append(diagnose(s,[] if s.get('custom') else data['physics'],() if s.get('custom') else items))
        except ValueError as e:out.append(dict(error=str(e),page=s['p'],method=s['method']))
    return out
