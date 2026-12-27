from charts312 import *
from pathlib import Path
import numpy as np
refs=json.loads(Path('reference/anchors.json').read_text('utf-8-sig'))
def normalize(s):
 return s.split('=')[-1].replace('°','').replace(' ','')
with pdf.open('reference/SCT015W120G3-4AG.pdf') as doc:
 g=extract312(doc)
 assert not g['errors'],g['errors']
out=[]
for k,v in refs.items():
 q=next(p for p in g['panels'] if str(p['fig'])==k and p['p']==v['page'])
 print(k,q['kind'],q['axes'],q['logs'],len(q['lines']),q['condition'])
 assert q['kind']==v['kind'] and q['axes']==v['axes'] and v['logs']==q['logs'] and v['count']==len(q['lines'])
 clean_panel(q,g['sizes'],True)
 l,t,r,b=v['box'];xa,xb,ya,yb=v['axes']
 for name,x,y in v['points']:
  line=next(s for s in q['lines'] if normalize(s['label'])==name)
  X,Y=physical(q,line).T
  u=(x-l)/(r-l);w=(b-y)/(b-t)
  if v['logs']=='xy':
   truex=xa*(xb/xa)**u;truey=ya*(yb/ya)**w
   result=10**np.interp(np.log10(truex),np.log10(X),np.log10(Y),left=np.nan,right=np.nan)
   diff=abs(np.log10(result/truey))/np.log10(yb/ya)
  else:
   truex=xa+u*(xb-xa);truey=ya+w*(yb-ya)
   result=np.interp(truex,X,Y,left=np.nan,right=np.nan)
   diff=abs(result-truey)/(yb-ya)
  out.append([k,name,x,y,truex,truey,result,diff*100])
  if not diff<=.03:print('review',out[-1])
with open('audit/anchors.csv','w',encoding='utf-8-sig',newline='')as f:
 w=csv.writer(f);w.writerow(['fig','label','px','py','X','reference','result','abs_percent_axis_span']);w.writerows(out)
err=np.array([r[-1] for r in out])
print('samples',len(err),'within3%',sum(err<=3),'median',np.nanmedian(err),'worst',np.nanmax(err))
