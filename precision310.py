"""Locate grid strokes independently of the numerical tick fit."""
import numpy as np
def fiducials(rgb,box,W,H,rx,ry):
 l,t,r,b=[v*4 for v in box]
 x0=max(0,round(l)-8);y0=max(0,round(t)-8)
 a=rgb[y0:round(b)+9,x0:round(r)+9].min(2)
 if not a.size:return []
 ink=np.minimum(1,(255.-a)/55.)
 refs=[]
 for axis,items,proj,offset,start,end,scale in [('x',rx,ink.mean(0),x0,l,r,4*W),('y',ry,ink.mean(1),y0,b,t,4*H)]:
  lines=np.flatnonzero(proj>.31)
  centres=[]
  for group in np.split(lines,np.where(np.diff(lines)>1)[0]+1):
   if len(group) and len(group)<16:centres.append(float(np.average(group,weights=proj[group]))+offset)
  used=set()
  for f,value in sorted(items):
   guess=start+f*(end-start)
   pt=min(centres,key=lambda x:abs(x-guess),default=None)
   if pt is None or abs(pt-guess)>max(9,.016*abs(end-start)) or pt in used:continue
   used.add(pt)
   refs.append(dict(axis=axis,pos=pt/scale,value=value,source='grid'))
 return refs
