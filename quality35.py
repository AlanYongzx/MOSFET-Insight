"""Evidence grading and reproducible scenario propagation."""
import hashlib,json
from collections import Counter
import numpy as np
from rebuild34 import sources,rebuild
from limits35 import check,ratings
from switch34 import solve

def grade(data,doc,confirmed):
    checks=data['physics']
    def mark(obj,key,bad,good,derived=False):
        stamp=hashlib.sha256(json.dumps([key,obj],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        g='E' if bad else 'D' if derived else 'A' if good and stamp in confirmed else 'B' if good else 'C'
        return dict(grade=g,stamp=stamp,reviewed=stamp in confirmed)
    params=[]
    for j,item in enumerate(doc['items']):
        pairs=[c for c in checks if c['kind']=='table' and c['dst']==item['p'] and c['test'].startswith(item['k']+' /') and c['ref']==item['vals'][1]]
        bad=bool(item.get('conflict') and not item.get('original')) or any(c['flag'] for c in pairs)
        params.append(mark(item,['item',j],bad,any(not c['flag'] for c in pairs)))
    data['grades']=params
    caps=sources(data)
    for s in data['series']+data['suggestions']+data['estimates']:
        derived=s.get('base') is not None
        k=s['k']
        pairs=[c for c in checks if (c['src']==s['p'] and c['test'].startswith(k+' ')) or
               (c['kind']=='curve' and c['dst']==s['p'] and c['test'].endswith('Δ'+k))]
        if s.get('custom') or derived:pairs=[]
        bad=any(c['flag'] for c in pairs)
        if k=='Coss' and not derived:
            info=data['diagnostics'][caps.index(s)]
            bad=bad or info.get('review') or bool(info.get('error'))
        s.update(mark(s,['line',doc['version']],bad,any(not c['flag'] for c in pairs),derived))
    for src,meta in zip(caps,data['diagnostics']):
        meta.update(grade=src['grade'],stamp=src['stamp'])
    data['limits']=ratings(doc)

def monte(doc,s,o):
    m=o['mc'];n=m['count'];seed=m['seed']
    if type(n)!=int or not 8<=n<=1000 or type(seed)!=int or not 0<=seed<=2147483647:raise ValueError('样本数须为 8–1000，种子为非负 32 位有符号整数')
    keys=['bus','current','L','dead','C']
    tol=[m[k] for k in keys]
    if not all(type(v) in (int,float) and 0<=v<=50 for v in tol):raise ValueError('每项相对容差须在 0–50%')
    factors=1+np.random.default_rng(seed).uniform(-1,1,(n,5))*np.array(tol)/100
    x,y=rebuild(s['points'])[0][1]
    outcomes=Counter();trials=[];times=[]
    for row in factors:
        a=dict(o,**{k:float(o[k]*r) for k,r in zip(keys,row[:4])})
        hit=None
        try:
            check(doc,a)
            if not s['points'][0][0]<a['bus']<=x[-1]:raise ValueError('超出曲线范围')
            if not .001<=a['L']<=100000 or not .01<=a['dead']<=1e6:raise ValueError('超出模型范围')
            z=solve(x,y*row[4],a['bus'],a['drive'],a['current'],a['L'],a['dead'],a['cp'],a['N'],a['direction']=='fall',False)
            check(doc,a,z['peakCurrent'])
            label=z['status'];hit=z['hit']
            if hit is not None:times.append(hit)
        except ValueError as ex:
            msg=str(ex)
            label='超出耐压限制' if 'VDSS' in msg else '超出 IDM' if 'IDM' in msg else msg
        outcomes[label]+=1
        trials.append([a[k] for k in keys[:4]]+[float(row[4]),label,hit])
    return dict(count=n,seed=seed,counts=dict(outcomes),trials=trials,
      times=np.percentile(times,[5,50,95]).tolist() if times else [],held=outcomes['已到轨并保持']/n)

