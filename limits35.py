"""Document-bound ratings and hard constraints for exploratory calculations."""
import re,math

def supplement_limits(doc,items,spec):
    present={i['k'] for i in items}
    for page in list(doc)[:4]:
        text=' '.join(page.get_text().split()).replace('−','-').replace('–','-').replace('‑','-')
        head=re.search('absolute maximum ratings',text,re.I)
        if not head:continue
        region=text[head.end():head.end()+1150]
        def add(k,m,lo,hi):
            if k in present:return
            g,label,unit=spec[k]
            phrase=m[0]
            box=page.search_for(phrase.split()[0])
            top=100*box[-1].y0/page.rect.height if box else 0
            items.append(dict(k=k,vals=[lo,None,hi],p=page.number+1,label=label,u=unit,group=g,c=phrase,
                        box=[top,min(100,top+4)],method='极限表 · 请核对'))
            present.add(k)
        m=re.search(r'(?:VGS Gate(?:-to)?-source voltage|Gate-source voltage VGS)\s*±\s*(\d+(?:\.\d+)?)\b',region,re.I)
        if m and 3<=float(m[1])<=50:add('VGS',m,-float(m[1]),float(m[1]))
        m=re.search(r'(?:TJ,?\s*Tstg\s*Operating Junction Temperature,?\s*Storage Temperature|Operating junction and storage temperature range TJ,?\s*Tstg|Tj Operating junction temperature(?: range)?)\s*(-\s*\d+)\s*to\s*\+?(\d+)\s*°',region,re.I)
        if m and 100<=float(m[2])<=250:add('TJ',m,float(m[1].replace(' ','')),float(m[2]))
        m=re.search(r'(?:IDM(?:\s*\(\d\))? (?:Drain current \(pulsed\)|Pulsed Drain Current(?:\(\d\))?)|Pulsed drain current [a-z]? ?IDM)\s*(-?\d+(?:\.\d+)?)\s*(?=A\b|Linear derating)',region,re.I)
        if m and 0<float(m[1])<=5000:add('IDM',m,None,float(m[1]))
        break

def ratings(doc):
    records=doc['items']
    def values(k,i):
        return [r['vals'][i] for r in records if r['k']==k and r['vals'][i]!=None and (not r.get('conflict') or r.get('original'))]
    def high(k):return min(values(k,2),default=None)
    def low(k):return max(values(k,0),default=None)
    raw=values('VDSS',0)
    return dict(v=min(raw) if raw else None,gMin=low('VGS'),gMax=high('VGS'),tjMin=low('TJ'),tjMax=high('TJ'),pulse=high('IDM'))

def check(doc,o,peak_current=None):
    lim=ratings(doc);unknown=[]
    def num(k,default=None):
        v=o.get(k,default)
        if type(v) not in (int,float) or not math.isfinite(v):raise ValueError('参数必须为有限数字 · '+k)
        return v
    v=lim['v']
    if not v or v<0:raise ValueError('缺少有效的正向 VDSS，当前半桥模型不支持负极性额定值')
    bus=num('bus');spike=num('spike',0);pct=num('derate',100)
    if bus<=0 or spike<0 or not 0<pct<=100:raise ValueError('请核对母线、非负尖峰和耐压利用率（0 至 100%）')
    cap=v*pct/100
    if bus+spike>=cap:raise ValueError(f'母线与尖峰合计 {bus+spike:g} V 达到或超过限值 {cap:g} V（VDSS {v:g} V）')
    if 'spike' not in o:unknown.append('未输入尖峰')
    for k,title,lo,hi in [('gateOn','开通 VGS','gMin','gMax'),('gateOff','关断 VGS','gMin','gMax'),('tj','结温','tjMin','tjMax')]:
        if o.get(k) is None:unknown.append(title+' 未输入');continue
        val=num(k)
        if lim[lo] is not None and val<lim[lo] or lim[hi] is not None and val>=lim[hi]:raise ValueError(title+' 超出允许范围或达到上限')
        if lim[lo] is None or lim[hi] is None:unknown.append(title+' 额定范围不全')
    if o.get('gateOn')!=None and o.get('gateOff')!=None and o['gateOn']<=o['gateOff']:raise ValueError('开通栅压应高于关断栅压')
    if not lim['pulse']:unknown.append('未取得脉冲电流上限')
    elif peak_current is not None and peak_current>=lim['pulse']:raise ValueError('单管换流电流达到或超过 IDM，请核对脉宽与 SOA')
    if any(o.get(k) is not None for k in ('soaV','soaI','soaT')):
        sv,si,st=[num(k) for k in ('soaV','soaI','soaT')]
        if min(sv,si,st)<=0 or sv>v:raise ValueError('SOA 限值无效或超出额定耐压')
        if bus+spike>sv or num('dead')>st or (peak_current is not None and peak_current>si):
            raise ValueError('超出手动 SOA 包络的电压、电流或脉宽限制')
        unknown.append('仅检查输入的 SOA 矩形包络，壳温、重复脉冲和实际均流未校验')
    else:unknown.append('SOA、脉宽和实际均流未校验')
    return dict(limits=lim,margin=cap-bus-spike,unknown=unknown,peak=peak_current)
