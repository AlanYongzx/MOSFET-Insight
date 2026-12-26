"""Conservative OCR fallback for CoolSiC PDFs whose ratings tables are images."""
import re
import numpy as np
from sic310 import render,runs,ocr

def blocks(pg):
 for info in pg.get_image_info():
  l,t,r,b=info['bbox']
  if r-l<340 or b-t<65 or b-t>445:continue
  a=render(pg,info['bbox'],3)[0]
  xs=runs((a<148).mean(0)>.54,5)
  if len(xs)==6 and xs[0]>.24*a.shape[1] and xs[-1]<.81*a.shape[1]:
   ys=runs((a[:,5:xs[0]-5]<145).mean(1)>.72,5)
   if len(ys)<3:continue
   yield a,xs,ys

def cell(a,l,t,r,b,digits=False):
 if b-t<15 or r-l<14:return ''
 return ocr(a[t+5:b-5,l+5:r-5],digits)

def read(pg):
 for a,xs,ys in blocks(pg):
  for t,b in zip(ys[1:],ys[2:]):
   if b-t>252 or b-t<34:continue
   cuts=[t]+[m for m in runs((a[:,xs[2]+6:xs[4]-6]<140).mean(1)>.84,4) if t+16<m<b-16]+[b]
   desc=cell(a,0,t,xs[0],b)
   if not desc.strip():continue
   vals=[cell(a,x,cuts[0],z,cuts[1],True) for x,z in zip(xs[1:4],xs[2:5])]
   yield desc,vals


def candidates(doc,spec):
 rules={'pulsed drain current':'IDM','operating junction temperature':'TJ',
  'thermal resistance, junction - case':'RθJC','drain-source breakdown voltage':'VDSS',
  'drain-source on-state resistance':'RDS(on)','input capacitance':'Ciss','output capacitance':'Coss',
  'reverse transfer capacitance':'Crss','gate charge total':'Qg','gate to drain charge':'Qgd',
  'output charge':'Qoss','output energy':'Eoss','gate threshold voltage':'VGS(th)'}
 found={}
 for pg in list(doc)[1:7]:
  for label,values in read(pg):
   name=re.sub(r'\s+\d+\)$','',label.lower().strip())
   key=rules.get(name)
   if not key or key in found:continue
   vals=[float(v) if re.fullmatch(r'\d+(?:\.\d+)?',v) else None for v in values]
   if key=='TJ':vals[:2]=[None,None]
   ns=[v for v in vals if v is not None]
   if not ns or ns!=sorted(ns) or min(ns)<=0:continue
   col=0 if key=='VDSS' else 2 if key in ['IDM','TJ','RθJC'] else 1
   if not vals[col]:continue
   found[key]=dict(k=key,p=pg.number+1,vals=vals,u=spec[key][2],c='图像表格 · '+label)
 return list(found.values())
