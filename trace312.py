"""Independent PDF subpath recovery, crossing-aware raster tracking and label association.

All geometry uses page points; callers own the mapping to physical units.
Label confidence is a heuristic review score, never a calibration guarantee.
"""
import re,math
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
import pymupdf as pdf

def _geometry(pg):
    cache=getattr(pg,'_trace312',None)
    if cache is None:
        cache=pg.get_drawings(),pg.get_text('dict',flags=0)['blocks']
        pg._trace312=cache
    return cache

def _subpaths(items):
    run=[]
    for item in items:
        if item[0] not in ('c','l'):
            if run:yield run
            run=[]
            continue
        a,b=item[1],item[-1]
        if run and abs(run[-1]-a)>.2:
            yield run
            run=[]
        if not run:run=[a]
        if item[0]=='c':
            c,d=item[2:4]
            n=max(4,min(40,math.ceil((abs(c-a)+abs(d-c)+abs(b-d))*.7)))
            for j in range(1,n):
                u=j/n;v=1-u
                run.append(a*(v**3)+c*(3*u*v*v)+d*(3*u*u*v)+b*(u**3))
        run.append(b)
    if run:yield run

def _pieces(pg,box):
    l,t,r,b=box;w=r-l;h=b-t
    for a in _geometry(pg)[0]:
        rect=a['rect']
        if rect.x1<l or rect.x0>r or rect.y1<t or rect.y0>b:continue
        color=a.get('color') or a.get('fill')
        if color is None or min(color)>.84 or len(a['items'])>24000:continue
        width=a.get('width') or 0
        if width>5 or (width==0 and len(a['items'])<4):continue
        style=(tuple(round(v,2) for v in color),round(width,2),a.get('dashes') or '')
        for run in _subpaths(a['items']):
            if len(run)<2:continue
            if len(run)==2 and (abs(run[1].x-run[0].x)<.05 or abs(run[1].y-run[0].y)<.05) and abs(run[0]-run[1])>.8*min(w,h):continue
            if len(run)==2 and max(run[0].x,run[1].x)<l+.05:continue
            z=np.array([(p.x,p.y) for p in run])
            # Filled outlines may double back along their opposite edge.
            if len(z)>5 and abs(z[0,0]-z[-1,0])<1 and np.ptp(z[:,0])>.2*w:
                z=z[:1+np.argmax(abs(z[:,0]-z[0,0]))]
            if z[-1,0]<z[0,0]:z=z[::-1]
            if (np.diff(z[:,0])<-.2).any():continue
            if z[-1,0]-z[0,0]<.015:continue
            if np.min(z[:,1])<t-3 or np.max(z[:,1])>b+3 or z[0,0]<l-3 or z[-1,0]>r+3:continue
            yield np.clip(z,[l,t],[r,b]),style

def _join(pieces,w):
    # Join only same-style segments, using tangent direction at intersections.
    active=[];done=[]
    for z,style in sorted(pieces,key=lambda p:p[0][0,0]):
        keep=[];best=None
        for seq,tag in active:
            q=seq[-1]
            dx,dy=z[0]-q[-1]
            if dx>max(4,.025*w):
                done.append((seq,tag));continue
            keep.append((seq,tag))
            if tag!=style or dx<-.22 or abs(dy)>5:continue
            a=q[-1]-q[-2];c=z[1]-z[0]
            cos=a@c/max(np.linalg.norm(a)*np.linalg.norm(c),1e-8)
            gap=math.hypot(dx,dy)
            if gap>.42 and (cos<.93 or abs(a[1]*dx-a[0]*dy)>.55*np.linalg.norm(a)):continue
            cost=gap+2*(1-cos)
            if cos>.35 and (best is None or cost<best[0]):best=cost,seq
        active=keep
        if best:best[1].append(z)
        else:active.append(([z],style))
    for seq,tag in done+active:yield np.vstack(seq),tag

def _vectors(pg,box,kind):
    l,t,r,b=box;w=r-l;h=b-t
    raw=list(_pieces(pg,box))
    if len(raw)>5500:return []
    found=[]
    for z,style in _join(raw,w):
        x,y=z.T
        if np.ptp(x)<w*(.075 if kind=='output' else .23) or np.ptp(y)<max(.5,.006*h):continue
        if len(x)==2 and np.ptp(x)<.45*w:continue
        if kind=='output' and (x[0]>l+.14*w or y[0]<b-.22*h):continue
        if kind in ('output','transfer','energy_v','energy_i','qoss','eoss') and y[-1]>y[0]-.005*h:continue
        if kind=='capacitance' and y[-1]<y[0]-.10*h:continue
        if np.abs(np.diff(y)).sum()>max(.7*h,3*np.ptp(y)):continue
        # Preserve original orientation by choosing one center point for coincident x's.
        x,idx=np.unique(x,return_index=True);y=y[idx]
        if len(x)<2:continue
        if any(abs(x[0]-a[0])<1 and abs(x[-1]-a[-1])<1 and np.max(np.abs(y-np.interp(x,a,c)))<.34 for a,c,_ in found):continue
        found.append((x,y,style))
    return sorted(found,key=lambda v:-np.ptp(v[0]))[:20]

def _labels(pg,panel):
    l,t,r,b=panel['box']
    lines=[]
    for a in _geometry(pg)[1]:
        for line in a.get('lines',[]):
            x,y,u,v=line['bbox']
            if t-1<(y+v)/2<b+1 and x>=l-10 and x<=r+12 and u<=r+45:
                s=''.join(v['text']for v in line['spans']).replace('−','-').replace('Ω','Ω').strip()
                if s:lines.append((s,(x+u)/2,(y+v)/2))
    names=[];volts=set();condition=[]
    kind=panel['kind']
    for i,(s,x,y) in enumerate(lines):
        a=re.sub(r'[\s_()]','',s).lower()
        if kind=='output':
            if a.startswith('vgs=') and a.endswith(',') and i+1<len(lines):
                a+=lines[i+1][0].lower().replace(' ','')
            if re.fullmatch(r'(?:vgs=)?[-\d.,]+v',a):
                volts.update(float(v)for v in re.findall(r'-?\d+(?:\.\d+)?',a))
                continue
        if kind=='transfer':
            match=re.fullmatch(r'(?:tj=?)?(-?\d+(?:\.\d+)?)°?c',a)
            if match:
                names.append((f'TJ={match[1]} °C',x,y));continue
        if a in ('ciss','coss','crss','eon','eoff','etot','eoss','qoss','err'):
            names.append((a.capitalize(),x,y));continue
        if re.search(r'(?:v(?:dd|ds|gs)|id|rg|tj|tc|f)=',a):
            condition.append(s.strip(' ,'))
    if kind=='output':
        for s in re.findall(r'T\s*J\s*=\s*[-\d.]+\s*°?\s*C',panel.get('title',''),re.I):condition.append(s)
    return names,sorted(volts),', '.join(dict.fromkeys(condition)) or str(panel.get('condition') or '')

def _distance(curve,x,y):
    # Point-to-segment distance works for steep or sparsely sampled traces.
    a,c,_=curve
    dx=np.diff(a);dy=np.diff(c)
    u=np.clip(((x-a[:-1])*dx+(y-c[:-1])*dy)/(dx**2+dy**2+1e-12),0,1)
    return np.min(np.hypot(a[:-1]+u*dx-x,c[:-1]+u*dy-y))

def _associate(pg,panel,curves):
    names,volts,condition=_labels(pg,panel)
    assignments={}
    l,t,r,b=panel['box'];h=b-t
    if curves and panel['kind']=='output' and len(volts)==len(curves):
        # Common origin. Rank at several interior columns, ignoring the clipped tails.
        start=max(x[0]for x,y,s in curves);stop=min(x[-1]for x,y,s in curves)
        if stop>start+.04*(r-l):
            cols=np.linspace(start+.4*(stop-start),stop,8)
            order=np.argsort([-np.median(np.interp(cols,x,y))for x,y,s in curves])
            for i,v in zip(order,volts):assignments[i]=(f'VGS={v:g} V',.84,['按栅压标注及曲线高低匹配，请核对'])
    elif names and curves:
        cost=np.array([[_distance(c,x,y)for _,x,y in names] for c in curves])
        for i,j in zip(*linear_sum_assignment(cost)):
            if cost[i,j]>max(h*.20,20):continue
            ambiguous=np.sum(cost[:,j]<cost[i,j]+1.5)>1
            assignments[i]=(names[j][0],.72 if ambiguous else .92,['多个分支靠近同一标注，请核对'] if ambiguous else [])
    return assignments,condition



def trace(pg,panel):
    box=panel['box'];kind=panel['kind']
    if box[2]-box[0]<10 or box[3]-box[1]<10:return []
    curves=_vectors(pg,box,kind)
    method='独立矢量路径'
    if not curves:
        curves=_raster(pg,box,kind)
        method='像素轨迹'
    assignment,condition=_associate(pg,panel,curves)
    out=[]
    for i,(x,y,style) in enumerate(curves):
        label,score,issues=assignment.get(i,(f'分支 {i+1}',.55,['缺少明确的曲线标注，请手动命名']))
        if style is None:
            score=min(.68,score)
            issues=issues+['图像追踪，交叉与断点请复核']
        # Retain short printed segments, adding collinear points solely for interpolation.
        if len(x)<8:
            u=np.unique(np.r_[x,np.linspace(x[0],x[-1],20)])
            y=np.interp(u,x,y);x=u
        if len(x)>1800:
            idx=np.linspace(0,len(x)-1,1800).astype(int);x=x[idx];y=y[idx]
        xy=np.c_[x,y].round(5)
        xy=xy[np.r_[True,np.diff(xy[:,0])>0]]
        out.append(dict(xy=xy.tolist(),label=label,condition=condition,confidence=score,issues=issues,method=method))
    return out

def _raster(pg,box,kind):


    l,t,r,b=box;w=r-l;h=b-t
    scale=min(5,720/max(w,h))
    pix=pg.get_pixmap(clip=pdf.Rect(box),matrix=pdf.Matrix(scale,scale),colorspace=pdf.csRGB)
    arr=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,3)
    H,W=arr.shape[:2]
    if min(H,W)<42:return []
    sat=np.ptp(arr,axis=2)
    ink=(arr.min(2)<157)|(sat>50)
    # Reject long straight bars without breaking off-axis strokes on either side.
    for mask in (ink,ink.T):
        proj=mask.mean(1)
        mask[proj>.64]=False
    margin=max(2,round(scale*.72))
    ink[:margin]=False;ink[-margin:]=False;ink[:,:margin]=False;ink[:,-margin:]=False
    # Mask embedded PDF glyphs. In a flattened bitmap the support/length tests
    # below suppress short glyph strokes instead.
    for block in _geometry(pg)[1]:
        for line in block.get('lines',[]):
            x0,y0,x1,y1=line['bbox']
            if l<x0<r and t<y0<b and x1-x0<w*1.25:
                ink[max(0,int(y0*scale)-pix.y):int(y1*scale)-pix.y,max(0,int(x0*scale)-pix.x):int(x1*scale)-pix.x]=False
    if not .001<ink.mean()<.29:return []
    # A skewed sweep follows both near-vertical and near-horizontal segments.
    sign=1 if kind=='capacitance' else -1
    yy,xx=np.nonzero(ink)
    u=xx+sign*yy*.68*W/H
    v=yy-sign*xx*.68*H/W
    step=max(2,W/250)
    bins=np.rint(u/step).astype(int)
    ix=np.lexsort((v,bins))
    vv=v[ix];bb=bins[ix]
    j=np.r_[0,np.flatnonzero((np.diff(bb)!=0)|(np.diff(vv)>max(2,3*H/W)))+1]
    center=(j+np.r_[j[1:],len(bb)]-1)//2
    reps=ix[center];splits=np.flatnonzero(np.diff(bins[reps]))+1
    # Candidate states carry slope and local color. Missed bins are allowed
    # at erased grids and crossings, with increasing penalty for long gaps.
    active=[];finished=[]
    for group in np.split(reps,splits):
        if not len(group) or len(group)>22:continue
        pos=bins[group[0]];peaks=v[group]
        keep=[]
        for track in active:
            if pos-track[0]>24:finished.append(track)
            else:keep.append(track)
        active=keep
        used=set()
        if active:
            hat=np.array([prev+(pos-last)*slope for last,prev,slope,_,_ in active])
            gap=np.array([pos-last for last,*_ in active])
            distance=abs(hat[:,None]-peaks)
            colors=arr[yy[group],xx[group]].astype(float)
            tone=np.array([a[3] for a in active])
            cost=distance+np.max(abs(tone[:,None]-colors),axis=2)*.027
            limit=(3.6+gap*1.05)*max(.8,H/540)
            cost[distance>limit[:,None]]=1e5
            for i,k in zip(*linear_sum_assignment(cost)):
                if cost[i,k]>1e4:continue
                last,y0,slope,color,pts=active[i]
                pts.append(group[k]);used.add(k)
                speed=(peaks[k]-y0)/(pos-last)
                speed=speed if len(pts)==2 else .82*slope+.18*speed
                active[i]=(pos,peaks[k],speed,.82*color+.18*colors[k],pts)
        for k,idx in enumerate(group):
            if k not in used:active.append((pos,v[idx],0,arr[yy[idx],xx[idx]].astype(float),[idx]))
    candidates=[]
    for *_,pts in finished+active:
        if len(pts)<.14*W/step or len(pts)<.52*(bins[pts[-1]]-bins[pts[0]]):continue
        x=xx[pts];y=yy[pts]
        if np.ptp(x)<(.09 if kind=='output' else .23)*W or np.ptp(y)<.01*H:continue
        if x[-1]-x[0]<.95*np.ptp(x) or np.any(np.diff(x)<-.022*W):continue
        if np.ptp(x)<.41*W and np.ptp(y)<.21*H:continue
        if kind=='output' and x[0]>.25*W:continue
        if kind in ('output','transfer','energy_i','energy_v','eoss','qoss') and y[-1]>y[0]:continue
        if kind=='capacitance' and y[-1]<y[0]-.05*H:continue
        if np.std(y-ndi.median_filter(y,5))>max(2,H*.007):continue
        x0=np.unique(x)
        if len(x0)<10:continue
        y0=np.bincount(x,y)[x0]/np.bincount(x)[x0]
        candidates.append(((x0+pix.x+.5)/scale,(y0+pix.y+.5)/scale,None))
    return sorted(candidates,key=lambda row:-np.ptp(row[0]))[:12]


