"""Calibrate monochrome Diagram panels. Do not fit axes to electrical table values."""
import re
import numpy as np
from scipy.ndimage import median_filter as median,label,binary_fill_holes,find_objects

def exponent(a,x,y):
    # The rightmost small connected component is the superscript.
    crop=a[max(0,y-18):y+13,x-72:x-12]<149
    cc,n=label(crop,np.ones((3,3)))
    glyphs=[(sl[1].stop,cc[sl]==j) for j,sl in enumerate(find_objects(cc),1)
            if sl[0].stop-sl[0].start>=7 and sl[1].stop-sl[1].start>=2]
    if len(glyphs)!=3:return None
    glyphs.sort(key=lambda t:t[0])
    g=glyphs[-1][1]
    h,w=g.shape
    if h>16 or h>=glyphs[1][1].shape[0]:return None
    if w/h<.56:return 1
    if (binary_fill_holes(g)^g).sum()>=3:return 0
    return None

def voltage(a,l,r,b,n,ocr):
    # Require redundant tick labels. A misread interior tick cannot change the range.
    for low,high in [(7,42),(4,35),(11,45)]:
        row=a[b+low:b+high,l-24:r+38]
        if not row.size:continue
        ticks=[int(s) for s in re.findall(r'\d+',ocr(row,True))]
        if len(ticks)<3 or ticks[0]!=0 or n%(len(ticks)-1):continue
        step=round(float(np.median(np.asarray(ticks[1:])/np.arange(1,len(ticks)))))
        if step<=0 or ticks[-1]!=step*(len(ticks)-1):continue
        if sum(x==step*j for j,x in enumerate(ticks))>=max(3,len(ticks)-1):return ticks[-1]

def axes(a,start,k,grid,ocr):
    xs,ys=grid(a,start)
    if len(xs)<4 or len(ys)<5:return
    h,w=a.shape
    xs=xs[xs<.95*w]
    if len(xs)<4:return
    l,r=map(int,[xs[0],xs[-1]])
    if r-l<w*.58 or np.std(np.diff(xs))>np.mean(np.diff(xs))*.11:return
    # Vertical grid strokes end before the tick labels, whose digits sometimes
    # appear as another horizontal rule after binarization.
    score=median((a[:,xs]<248).mean(1),15)
    end=np.flatnonzero((score>.48)&(np.arange(h)<.91*h))
    if not len(end):return
    ys=ys[ys<=end[-1]+4]
    if len(ys)<5:return
    t,b=map(int,[ys[0],ys[-1]])
    if b-t<.55*h:return
    xmax=voltage(a,l,r,b,len(xs)-1,ocr)
    if not xmax:return
    if k=='Coss':
        decades=round((len(ys)-1)/9)
        if not 2<=decades<=5:return
        # Compare *all* minor ticks to their expected log positions, allowing
        # a missing grid line or two at the printed curve.
        expected=np.array([t+(j+1-np.log10(q))*(b-t)/decades for j in range(decades) for q in range(10,1,-1)])
        if (abs(expected[:,None]-ys).min(1)>5).sum()>2:return
        power=exponent(a,l,b)
        if power is None:
            # Infer only from a separately legible power-of-ten label.
            votes=[]
            for j in [0,1,decades-1]:
                y=round(t+(b-t)*j/decades)
                z=ocr(a[y-16:y+18,l-76:l-3],True)
                if re.fullmatch('10[0-5]',z):votes.append(int(z[-1])+j-decades)
            if not votes or len(set(votes))!=1 or votes[0] not in (0,1):return
            power=votes[0]
        return (l,t,r,b),[0,xmax,10**power,10**(power+decades)],'y'
    if np.std(np.diff(ys))>.13*np.mean(np.diff(ys)):return
    top=ocr(a[t-16:t+18,l-76:l-3],True)
    if re.fullmatch(r'\d+(?:\.\d+)?',top) and float(top)>0:
        return (l,t,r,b),[0,xmax,0,float(top)],''



def temperature(a,start,grid,ocr,runs):
    """Match only linear normalized RDS versus Tj, never the ID sweep."""
    xs,ys=grid(a,start)
    xs=xs[xs<.95*a.shape[1]]
    if len(xs)!=10 or len(ys)<6:return
    l,r=map(int,[xs[0],xs[-1]])
    if np.std(np.diff(xs))>3:return
    score=median((a[:,xs]<248).mean(1),15)
    end=np.flatnonzero((score>.48)&(np.arange(len(score))<.91*len(score)))
    if not end.size:return
    ys=ys[ys<=end[-1]+4]
    if len(ys)<5 or np.std(np.diff(ys))>3:return
    t,b=map(int,[ys[0],ys[-1]])
    line=ocr(a[b+4:b+38,l-26:r+34])
    if re.findall(r'\d+',line)!=['50','25','0','25','50','75','100','125','150','175']:return
    label=ocr(a[-60:-5,8:-9])
    m=re.search(r'=\s*(1[02568]|20)\s*V\b',label,re.I)
    top=ocr(a[t-16:t+18,l-76:l-3],True)
    base=ocr(a[b-16:b+18,l-76:l-3],True)
    if not all(re.fullmatch(r'\d+\.\d+',v)for v in [top,base]):return
    lo,hi=float(base),float(top)
    if not 0<=lo<1<hi<=5:return
    points=[]
    for j in range(l+5,r-5,3):
        ink=runs((a[t:b,j-3:j+4]<85).any(1),4)
        if len(ink)==1:points.append([-50+225*(j-l)/(r-l),hi-ink[0]*(hi-lo)/(b-t)])
    if len(points)<60:return
    x,y=np.array(points).T
    if np.diff(x).max()>10 or x[0]>-40 or x[-1]<164 or np.max(abs(np.diff(y)))>.09:return
    if abs(np.interp(25,x,y)-1)>.055 or y[-1]<1.1:return
    return (l,t,r,b),[-50,175,lo,hi],points,(m[1]+' V · 原图栅压待核对' if m else '请核对原图栅压')

def layers(pg,keys,render,trace):
    """Some translated PDFs use a bitmap plot with separate positioned text ticks."""
    words=pg.get_text('words')
    for i in pg.get_image_info():
        l,t,r,b=i['bbox']
        if not (200<r-l<240 and 200<b-t<260):continue
        txt=' '.join(s for x,y,_,_,s,*_ in words if l-38<x<r and t-32<y<t)
        if 'capacitanc' in txt.lower():k='Coss'
        elif 'stored energy' in txt.lower():k='Eoss'
        elif 'output charge' in txt.lower():k='Qoss'
        else:continue
        xx=sorted(((x+u)/2,int(s)) for x,y,u,v,s,*_ in words if l-7<x<r and abs(y-b)<5 and s.isdigit())
        yy=sorted(((y+v)/2,int(s)) for x,y,u,v,s,*_ in words if l-22<x<l-2 and t-9<y<b and s.isdigit())
        if len(xx)<4 or len(yy)<4:continue
        if not all(np.std(np.diff(seq,axis=0),axis=0)[0]<3 and np.ptp(np.diff(seq,axis=0)[:,1])==0 for seq in [xx,yy]):continue
        if xx[0][1] or xx[-1][1]<=0 or yy[0][1]<=yy[-1][1]:continue
        if k=='Coss':
            if not 100<=yy[-1][1]<yy[0][1]<=106:continue
            mi,ma=10**(yy[-1][1]-100),10**(yy[0][1]-100)
        else:
            mi,ma=yy[-1][1],yy[0][1]
        axes=[0,xx[-1][1],mi,ma]
        logs='y' if k=='Coss' else ''
        box=[xx[0][0],yy[0][0],xx[-1][0],yy[-1][0]]
        a=render(pg,box,4)[0]
        for threshold in (80,105,130):
            pts=trace(np.where(a<threshold,a,255).astype('uint8'),axes,logs,k)
            if pts:
                yield dict(k=k,p=pg.number+1,unit={'Coss':'pF','Eoss':'μJ','Qoss':'nC'}[k],axes=axes,logs=logs,box=box,size=[pg.rect.width,pg.rect.height],points=pts,method='自动识别 · 分层图表',note='按文字刻度配准 · 请核对图例',fig=k)
                break

def paired_vectors(pg):
    """Match energy and charge to their own local label, axes and vector path."""
    words=[((l+r)/2,(t+b)/2,s) for l,t,r,b,s,*_ in pg.get_text('words')]
    for x,y,k in words:
        if k not in ('Qoss','Eoss'):continue
        unit='nC' if k=='Qoss' else 'μJ'
        if not any(abs(X-x)<4 and abs(Y-y)<50 and unit in s.replace('µ','μ') for X,Y,s in words):continue
        for path in pg.get_drawings():
            rect=path['rect']
            if not (10<rect.x0-x<45 and 155<rect.width<260 and rect.y0<y<rect.y1 and 120<rect.height<252):continue
            if len(path['items'])<25 or any(q[0]!='l'for q in path['items']):continue
            ticks=[(X,Y,int(s))for X,Y,s in words if s.isdigit() and len(s)<6]
            xt=sorted((X,n)for X,Y,n in ticks if rect.x0-6<X<rect.x1+6 and 4<Y-rect.y1<18)
            yt=sorted((Y,n)for X,Y,n in ticks if 3<rect.x0-X<20 and rect.y0-55<Y<rect.y1+4)
            if min(len(xt),len(yt))<4 or xt[0][1] or yt[-1][1]:continue
            if any(np.ptp(np.diff(seq,axis=0)[:,1])>0 or np.std(np.diff(seq,axis=0)[:,0])>3 for seq in [xt,yt]):continue
            l,r=xt[0][0],xt[-1][0];t,b=yt[0][0],yt[-1][0]
            z,m=xt[-1][1],yt[0][1]
            if not (z>0 and m>0 and b-t>150):continue
            points=[path['items'][0][1]]+[i[2] for i in path['items']]
            xy=np.array([(max(0,(p.x-l)/(r-l)*z),max(0,(b-p.y)/(b-t)*m)) for p in points])
            if np.diff(xy[:,0]).min()<=0 or np.diff(xy[:,1]).min()<-.01*m or xy[-1,1]>1.02*m:continue
            yield dict(k=k,p=pg.number+1,unit=unit,logs='',axes=[0,z,0,m],box=[l,t,r,b],
                       size=[pg.rect.width,pg.rect.height],points=xy.round(6).tolist(),fig=k,
                       method='自动识别 · 独立矢量图框',note='按本图单位、刻度和矢量路径关联')
            break

