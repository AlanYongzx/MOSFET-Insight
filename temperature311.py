from parser import pdf,lock,rows
import re
def supplement(path):
 with lock,pdf.open(path) as doc:
  for i in range(min(4,len(doc))):
   ls=rows([(x,(y+y1)/2,w) for x,y,x1,y1,w,*_ in doc[i].get_text('words')])
   for j,line in enumerate(ls):
    if not re.search(r'\bTJ\b.*operating junction',line,re.I):continue
    for v in [line,*ls[max(0,j-1):j],*ls[j+1:j+2]]:
     if v!=line and not (v==ls[j-1] and re.match(r'^[-−–]\s*\d+',v) or re.search('junction (and|,|.*storage)|junction,',line,re.I) and re.search(r'tstg|range|storage|temperature',v,re.I)):continue
     m=re.search(r'[-−–]\s*(?:40|55|65)\s*to\s*\+?(1[0257]5|150|200)\b',v,re.I)
     if not m and v==line:m=re.search(r'\b(125|150|175|200)\s*°C',line)
     if m:return dict(value=float(m[1]),p=i+1,text=line+(' · '+v if v!=line else ''))
