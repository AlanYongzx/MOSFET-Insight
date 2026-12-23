"""Calibrate a PDF plot and track ink between user-specified anchors."""
import numpy as np
from parser import pdf, lock
from curves import integrate

def follow(ink, start, end):
    # Dynamic programming with a weak straight-line prior across gaps and grids.
    height,width=ink.shape
    rows=np.arange(height)
    score=np.where(rows==start,0.,1e9)
    back=np.empty((width,height),np.int16)
    shifts=np.arange(-6,7)[:,None]
    prev=(rows+shifts).clip(0,height-1)
    penalty=.115*abs(shifts)
    for x in range(1,width):
        costs=score[prev]+penalty
        idx=costs.argmin(axis=0)
        back[x]=prev[idx,rows]
        target=start+(end-start)*x/(width-1)
        score=costs[idx,rows]-ink[:,x]+.004*abs(rows-target)
    y=end
    path=[y]
    for x in range(width-1,0,-1):
        y=int(back[x,y])
        path.append(y)
    path[-1]=start
    return path[::-1]

def trace(path, cfg):
    p=int(cfg['p'])
    k,unit=cfg['kind'].split('|')
    if (k,unit) not in [('RDS(on)','×'),('RDS(on)','mΩ'),('Coss','pF'),('Qoss','nC'),('Eoss','μJ')]:
        raise ValueError('参数或单位无效')
    logs=cfg['logs']
    a,z,m,n=map(float,cfg['axes'])
    if not (-273<=a<z<=1e8 and 0<=m<n<=1e10 and (k=='RDS(on)' or a>=0)
            and logs in ('','x','y','xy') and ('x' not in logs or a>0) and ('y' not in logs or m>0)):
        raise ValueError('范围必须递增，对数轴起点必须大于 0')
    xy=np.array(cfg['xy'],float)
    if xy.ndim!=2 or xy.shape[1]!=2 or not 4<=len(xy)<=500 or not ((xy>=0)&(xy<=1)).all():
        raise ValueError('请点选图框左下、右上和至少两个曲线锚点')
    with lock,pdf.open(path) as doc:
        if not 1<=p<=len(doc): raise ValueError('页码无效')
        page=doc[p-1]
        size=[page.rect.width,page.rect.height]
        pix=page.get_pixmap(matrix=pdf.Matrix(*(2*[min(2.4,2600/max(size))])),colorspace=pdf.csRGB)
    w,h=pix.width,pix.height
    (l,b),(r,t),*anchors=np.rint(xy*[w-1,h-1]).astype(int).tolist()
    anchors.sort()
    if r-l<20 or b-t<20 or any(not(l-4<=x<=r+4 and t-4<=y<=b+4) for x,y in anchors):
        raise ValueError('检查图框方向和曲线点的位置')
    anchors=[(max(l,min(r,x)),max(t,min(b,y))) for x,y in anchors]
    if any(v[0]<=u[0] for u,v in zip(anchors,anchors[1:])):raise ValueError('锚点横坐标不能重复')
    points=anchors
    if cfg['auto']:
        ink=1-np.frombuffer(pix.samples,np.uint8).reshape(h,w,3)[t:b+1,l:r+1].min(axis=2)/255.
        ink[ink.mean(axis=1)>.38]*=.18
        ink[:,ink.mean(axis=0)>.38]*=.18
        points=[anchors[0]]
        for (x,y),(xx,yy) in zip(anchors,anchors[1:]):
            track=follow(ink[:,x-l:xx-l+1],y-t,yy-t)
            points.extend((x+i,t+j) for i,j in enumerate(track) if i)
    def scale(u,lo,hi,axis):
        return lo*(hi/lo)**u if axis in logs else lo+(hi-lo)*u
    data=[[scale((x-l)/(r-l),a,z,'x'),scale((b-y)/(b-t),m,n,'y')] for x,y in points]
    if k=='RDS(on)' and min(y for x,y in data)<=0:raise ValueError('电阻须为正')
    note=str(cfg.get('note',''))[:100]
    out=dict(k=k,p=p,fig='手动标定',unit=unit,logs=logs,axes=[a,z,m,n],points=data,
             note='用户 · '+note,size=size,method='锚点追踪' if cfg['auto'] else '手动取点',
             box=[l*size[0]/(w-1),t*size[1]/(h-1),r*size[0]/(w-1),b*size[1]/(h-1)])
    return [out]+([integrate(out,key) for key in ('Qoss','Eoss')] if k=='Coss' else [])
