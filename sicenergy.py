"""Read the lower-right CoolSiC Eoss(VDS) plot using independent linear tick labels."""
import re
import numpy as np
from sic310 import render, runs, ocr


def _limit(labels,origin,end):
    values=[(p,float(s.strip('.'))) for p,s in labels if re.fullmatch(r'\d+(?:\.\d*)?',s)]
    # Require the full-scale label plus at least two interior labels.
    for p,v in values:
        if v<=0 or abs(p-end)>10:
            continue
        interior=[(x-origin)/(end-origin) for x,y in values
                  if 0<y<v and abs((x-origin)/(end-origin)-y/v)<.032]
        if len(interior)>=2 and max(interior)-min(interior)>.22:
            return v


def recover(pg,keys):
    if 'Eoss' not in keys:
        return []
    title=''.join(pg.get_text(clip=(298,408,560,491)).lower().split())
    if not ('typicalcossstoredenergy' in title and 'eoss=f(vds)' in title):
        return []
    # The tiny rotated unit is ambiguous under OCR. Require a matching table in µJ.
    text=' '.join(' '.join(d.get_text() for d in list(pg.parent)[2:6]).split())
    ref=re.search(r'Eoss\s+VDS\s*=\s*(\d+)\s*V\b.{0,100}?\s(\d+(?:\.\d+)?)\s*[µμu]J\b',text)
    if not ref:
        return []
    a,u,v=render(pg,(296,480,573,782),4)
    xs=[x for x in runs((a<134).mean(0)>.53,6) if 100<x<1050]
    ys=runs((a<134).mean(1)>.56,6)
    if len(xs)!=2 or not ys or xs[-1]-xs[0]<650:
        return []
    l,r=xs
    tops=[y for y in ys if 20<y<130]
    bottoms=[y for y in ys if 810<y<1080]
    if not tops or not bottoms:
        return []
    t,b=max(tops),min(bottoms)
    xmax=_limit([(z,ocr(a[b+22:b+84,z-44:z+44],True))
                 for z in runs((a[b+22:b+84,:]<135).any(0),11) if l-10<=z<=r+12],l,r)
    ymax=_limit([(z,ocr(a[z-17:z+20,l-77:l-7],True))
                 for z in runs((a[:,l-73:l-8]<125).any(1),11) if t-10<z<b+10],b,t)
    if not xmax or not ymax:
        return []
    xy=[]
    for x in range(l+9,r-6,3):
        yy=runs((a[t+6:b-6,x-1:x+2]<135).any(1),4)
        if x-l<.46*(r-l):
            yy=[y for y in yy if y>.22*(b-t)]
        if len(yy)==1:
            xy.append([xmax*(x-l)/(r-l),ymax*(b-t-6-yy[0])/(b-t)])
    if len(xy)<120:
        return []
    x,y=np.array(xy).T
    if (x[0]>.12*xmax or x[-1]<.97*xmax or np.diff(x).max()>.04*xmax or
            y[0]>.06*ymax or y[-1]<.3*ymax or np.diff(y).min()<-.02*ymax or
            np.diff(y).max()>.05*ymax):
        return []
    # Only use a measured in-range value or the last visible pixel near the frame.
    voltage,energy=map(float,ref.groups())
    if not x[0]<=voltage<=xmax or energy<=0 or abs(np.interp(voltage,x,y)/energy-1)>.12:
        return []
    return [dict(k='Eoss',p=pg.number+1,unit='μJ',logs='',axes=[0,xmax,0,ymax],
                 box=[(u+l)/4,(v+t)/4,(u+r)/4,(v+b)/4],
                 size=[pg.rect.width,pg.rect.height],fig='Eoss',
                 method='自动识别 · 储能曲线',note='单位按原表 µJ 核对 · 图框遮挡端点不外推',
                 points=np.round(xy,6).tolist())]
