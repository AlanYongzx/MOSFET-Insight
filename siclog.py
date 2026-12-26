"""Log-log CoolSiC plots with partial decades and dashed Coss traces."""
import re
import numpy as np
from sic310 import render, runs, ocr, textplots


def _fit(labels, reverse=False):
    # At least three powers of ten must agree; the last tick need not be the frame.
    good = [(x,np.log10(float(s))) for x,s in labels if re.fullmatch(r'10{0,5}|0\.1',s)]
    if len(good)<3:
        return
    x,y=np.array(good).T
    m,b=np.polyfit(x,y,1)
    if (m<0)!=reverse or abs(m)<.001 or abs(m)>.014 or max(abs(m*x+b-y))>.03:
        return
    return lambda v: 10**(m*v+b)


def _box(pg):
    for k,box,axes,logs in textplots(pg):
        if k!='Coss' or logs!='xy':
            continue
        l,t,r,b=box
        # Labels in these PDFs sit a few points below gridline centres.
        a,u,v=render(pg,(l-5,t-66,r+22,b+10),4)
        hor=runs((a<135).mean(1)>.72,5)
        vert=runs((a<135).mean(0)>.65,5)
        if len(vert)!=2 or len(hor)<2:
            continue
        grid=runs((a<245).mean(1)>.55,4)
        top=next((z for z in reversed(hor[:-1]) if hor[-1]-z>600),None)
        if top is None:
            continue
        ticks=[(int((x+r0)*2-u),s) for x,y0,r0,b0,s,*_ in pg.get_text('words')
               if b+5<(y0+b0)/2<b+17 and l-7<(x+r0)/2<r+6]
        fx=_fit(ticks)
        if fx and len(grid)>=20:
            step=np.median([grid[-1]-grid[-10],grid[-10]-grid[-19]])
            if abs(step*np.log10(axes[3]/axes[2])/(4*(b-t))-1)>.06:continue
            yield a,u,v,vert[0],top,vert[-1],hor[-1],fx,lambda z:axes[2]*10**((hor[-1]-z)/step)
    words=pg.get_text('words')
    for pic in pg.get_image_info():
        l,t,r,b=pic['bbox']
        if 210<r-l<285 and 215<b-t<315:
            title=' '.join(s for x,y,_,_,s,*_ in words if l-18<x<r and t-82<y<t)
            if 'capacitance as' not in title.lower():
                continue
            a,u,v=render(pg,pic['bbox'],4)
            xs=runs((a<135).mean(0)>.55,6)
            ys=runs((a<135).mean(1)>.55,6)
            if len(xs)!=2 or len(ys)!=2:
                continue
            l,r=xs
            t,b=ys
            if l<104 or b-t<650 or r-l<620:
                continue
            fx=_fit([(x,ocr(a[b+22:b+69,x-43:x+45],True))
                     for x in runs((a[b+22:b+69]<130).any(0),11) if x>=l-9])
            fy=_fit([(y,ocr(a[max(0,y-18):y+19,l-103:l-7],True).strip('.'))
                     for y in runs((a[:,l-98:l-6]<125).any(1),11) if t-10<y<b+10],True)
            if fx and fy:
                yield a,u,v,l,t,r,b,fx,fy
        elif r-l>475 and 270<b-t<330 and t>390:
            # Older Figure layouts. Require two independently calibrated log axes.
            a,u,v=render(pg,(l,t,(l+r)/2,b),4)
            yy=runs((a[:760,160:270]<100).any(1),15)
            xx=runs((a[776:831]<100).any(0),16)
            if len(yy)<4 or len(xx)<4 or min(xx)<240:
                continue
            fx=_fit([(x,ocr(a[776:831,x-62:x+62],True)) for x in xx])
            fy=_fit([(y,ocr(a[max(0,y-25):y+25,95:275],True)) for y in yy],True)
            if fx and fy:
                yield a,u,v,xx[0],yy[0],xx[-1],yy[-1],fx,fy


    yield from _legacy_grid(pg)

def _track(a):
    # Ignore legend cells. Work from right to left until Coss and Ciss overlap.
    h,w=a.shape
    samples=[]
    for x in range(w-12,9,-3):
        part=a[:,x-8:x+9]
        ys=[y for y in runs((part<127).any(1),5) if 7<y<h-7]
        if x<w*.35:
            ys=[y for y in ys if .19*h<y<.73*h]
        if len(ys)!=3:
            continue
        first,y,last=ys
        if y-first<12 or last-y<14:
            continue
        if samples:
            dx=samples[-1][0]-x
            dy=y-samples[-1][1]
            if dx>w*.12:
                break
            if dy>10+dx*.2 or dy<-(24+dx*3):
                continue
        samples.append((x,y))
    if len(samples)<30:
        return
    x,y=np.array(samples[::-1]).T
    if np.ptp(x)<w*.47 or np.ptp(y)<h*.06 or np.corrcoef(x,y)[0,1]<.84:
        return
    return x,y


def recover(pg,keys):
    if 'Coss' not in keys:
        return []
    for a,u,v,l,t,r,b,fx,fy in _box(pg):
        result=_track(a[t:b,l:r])
        if result is None:
            continue
        x,y=result
        axes=[float(fx(l)),float(fx(r)),float(fy(b)),float(fy(t))]
        if not (0.01<=axes[0]<10 and 100<=axes[1]<=5000 and
                0.02<axes[2]<100 and 100<=axes[3]<1e6):
            continue
        return [dict(k='Coss',p=pg.number+1,unit='pF',logs='xy',axes=axes,
                     box=[(u+l)/4,(v+t)/4,(u+r)/4,(v+b)/4],
                     size=[pg.rect.width,pg.rect.height],fig='Coss',
                     method='自动识别 · 对数刻度拟合',note='虚线候选 · 仅限可分离区间，低压交叠段未外推',
                     points=np.c_[fx(x+l),fy(y+t)].round(6).tolist())]
    return []



def _legacy_grid(pg):
    """Fit major ticks from the recurring 1-to-2 interval and check printed scale."""
    for extended in (True,False):
        yield from _legacy_pass(pg,extended)

def _legacy_pass(pg,extended):
    for rect in [(30,415,300,680),(24,433,295,765),(290,100,575,423)]:
        a,u,v=render(pg,rect,4)
        gx=np.array(runs((a<248).mean(0)>.41,4))
        gy=np.array(runs((a<248).mean(1)>.38,4))
        if min(len(gx),len(gy))<22:continue
        def cluster(lines,reverse):
            gaps=np.diff(lines)
            roots=lines[int(reverse):len(lines)-1+int(reverse)][(gaps>48)&(gaps<82)]
            if len(roots)<3:return
            for z in roots:
                near=roots[roots>=z]
                if len(near)<3:return
                for pitch in np.diff(near):
                    if not 155<=pitch<=260:continue
                    major=[z]
                    for j in range(1,5):
                        pos=z+j*pitch
                        tick=lines[np.argmin(abs(lines-pos))]
                        if abs(tick-pos)>9:break
                        major.append(tick)
                    if len(major)<3:continue
                    if reverse:
                        expected=major[0]-pitch
                        if min(abs(lines-expected))<(9 if extended else 7):major.insert(0,lines[np.argmin(abs(lines-expected))])
                        if extended and len(major)>=3:
                            expected=major[0]-np.median(np.diff(major))
                            if min(abs(lines-expected))<(9 if extended else 7):major.insert(0,lines[np.argmin(abs(lines-expected))])
                    if len(major)<4:continue
                    if not reverse and major[0]<90:continue
                    if reverse and major[-1]<540:continue
                    if min(np.diff(major))>150 and np.std(np.diff(major))<5:return major
        xx=cluster(gx,False);yy=cluster(gy,True)
        if not xx or not yy:continue
        l,r=xx[0],xx[-1];t,b=yy[0],yy[-1]
        if b>len(a)-37 or l<120:continue
        labels_x=[(x,ocr(a[b+12:b+82,x-65:x+65],True).strip('.')) for x in xx]
        labels_y=[(y,ocr(a[max(0,y-27):y+27,l-165:l-9],True).strip('.')) for y in yy]
        fx=_fit(labels_x);fy=_fit(labels_y,True)
        if fx and fy:yield a,u,v,l,t,r,b,fx,fy



