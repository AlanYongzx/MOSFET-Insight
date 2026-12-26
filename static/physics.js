'use strict';
const Physics=(()=>{
 const check=(ok,message)=>{if(!ok)throw new Error(message)}
 function num(obj,key,lo=-Infinity,hi=Infinity){
  const n=obj[key]
  check(typeof n==='number'&&Number.isFinite(n)&&n>=lo&&n<=hi,'请检查必填参数和输入范围')
  return n
 }
 function interp(a,x){
  check(x>=a[0][0]&&x<=a.at(-1)[0],'输入超出曲线覆盖范围，已停止外推')
  let l=0,h=a.length-1
  while(h-l>1){let i=(l+h)>>1;if(a[i][0]>x)h=i;else l=i}
  return a[l][1]+(x-a[l][0])*(a[h][1]-a[l][1])/(a[h][0]-a[l][0])
 }
 function sources(d,series){
  const find=k=>d.items.find(r=>r.k===k&&Number.isFinite(r.vals[k==='VDSS'?0:2]))||d.items.find(r=>r.k===k)
  const thermal=[]
  for(const s of series.filter(r=>r.k==='RDS(on)'&&!r.note.includes('壳温'))){
   if(s.points[0][0]>25||s.points.at(-1)[0]<25)continue
   if(s.unit==='mΩ'){
    thermal.push({s,label:s.note+' · 绝对值',r25:interp(s.points,25)})
    continue
   }
   const gate=Number(s.note.match(/([\d.]+)\s*V\b/)?.[1])
   for(const r of d.items.filter(r=>r.k==='RDS(on)'&&(!r.conflict||r.original))){
    const c=r.c.replace(/\s+/g,'').toUpperCase()
    if(!/T(?:V?J|C)=25(?:\.0+)?°C/.test(c)||Number(c.match(/VGS(?:\(ON\))?=([\d.]+)V/)?.[1])!==gate)continue
    for(const j of [1,2])if(r.vals[j]>0)thermal.push({s,r25:r.vals[j],base:r, label:s.note+' · '+(j===1?'Typ':'Max')+' '+r.vals[j]+' mΩ'})
   }
  }
  thermal.sort((a,b)=>Number(a.label.includes('Max'))-Number(b.label.includes('Max')))
  const charges=series.filter(s=>s.k==='Qoss').map(s=>({s,cap:series.find(c=>c.k==='Coss'&&c.custom===s.custom),label:(s.custom?'标定 #'+s.custom+' · ':'')+(s.base>0?'ΔQ · ':s.base===0?'Q · ':'原图 · ')+s.method+' / P.'+s.p}))
  const cap=series.find(s=>s.k==='Coss')
  const jc=find('RθJC'),tj=find('TJ')
  return {thermal,charges,cap,jc,theta:jc?.vals[2]??jc?.vals[1],tmax:tj?.vals[2],tmin:tj?.vals[0],rating:find('VDSS')?.vals[0]}
 }
 function heat(src,o){
  const model=src.thermal[o.model]
  check(model,'无匹配的温度曲线与基准电阻，请检查手册条件')
  const {s,r25}=model,a=s.points, rms=num(o,'rms',0,1e5),other=num(o,'other',0,1e6)
  const ref=num(o,'ref',-273,1000),jc=o.mode==='fixed'?0:num(o,'jc',.00001,1e4)
  const theta=jc+(o.mode==='ambient'?num(o,'cs',0,1e4)+num(o,'sa',0,1e4):0)
  const max=num(src,'tmax'),min=Math.max(a[0][0],src.tmin??-273)
  const denom=interp(a,25),res=t=>r25*interp(a,t)/denom
  const p25=rms*rms*r25/1000,trace=[]
  let t=ref
  for(let n=0;n<100;n++){
   check(t<max,'迭代达到或超过手册最高结温 '+max+' °C，停止计算')
   check(t>=min&&t<=a.at(-1)[0],'温度越出曲线或额定范围，停止计算，不作外推')
   const r=res(t),p=rms*rms*r/1000,total=p+other,next=ref+theta*total
   trace.push({t,r,p,next})
   if(Math.abs(next-t)<1e-6&&next<max&&next<=a.at(-1)[0]){
    const lo=Math.max(t-.001,min),hi=Math.min(t+.001,a.at(-1)[0])
    const gain=theta*rms*rms*(res(hi)-res(lo))/(hi-lo)/1000
    check(gain<1,'热反馈过强，未得到稳定工作点')
    return {t,r,p,total,theta,p25,margin:max-t,trace,gain,r25}
   }
   t=next
  }
  throw Error('100 次迭代仍未收敛，请检查电流与散热条件')
 }
 function charge(src,o){
  const s=src.charges[o.source]?.s
  const v=num(o,'bus',.001,1e5)
  check(v<num(src,'rating'),'母线电压已达到或超过器件耐压')
  if(o.source==='manual')return {single:num(o,'manual',.000001,1e8),basis:'手动输入单管总电荷'}
  check(s,'缺少电荷数据')
  const delta=interp(s.points,v)
  if(!s.base)return {single:delta,basis:s.base===0?'从 0 V 积分':s.custom?'用户标定 Qoss':'厂家 Qoss 原图'}
  let low=0,partial=false,basis='仅区间电荷'
  if(o.fill==='estimate'){
   const cap=src.charges[o.source].cap||src.cap
   check(cap?.points[0][0]===s.base,'缺少对应 Coss 起点')
   low=cap.points[0][1]*s.base/1000;basis='低压段恒电容近似'
  }else if(o.fill==='known'){
   low=num(o,'low',.000001,1e8);basis='补入低压段电荷'
  }else partial=true
  return {single:delta+low,delta,low,partial,basis,base:s.base}
 }
 // Current in the required commutation direction, i(t) = i0 + a*t.
 // A * ns = nC.  Parasitic capacitance is per switching node.
 function zvs(src,o){
  const q=charge(src,o),n=num(o,'parallel',1,1000)
  check(Number.isInteger(n),'并联数必须为整数')
  const need=2*n*q.single+num(o,'cp',0,1e7)*o.bus/1000
  check(need>0,'电荷不足以计算，请补足低压段')
  const dt=num(o,'dead',.001,1e7),reserve=num(o,'reserve',0,1e7)
  const t=dt-reserve
  check(t>0,'可用死区必须大于 0，请检查扣除时间')
  const i=num(o,'current',-1e5,1e5),a=num(o,'slope',-1e6,1e6)/1000
  const minAt=u=>Math.max(0,-a*u,need/u-a*u/2)
  const until=a<0?Math.max(0,-i/a):Infinity
  const reverse=i<0||i+a*t<0
  const available=reverse?null:t*(i+a*t/2)
  const disc=i*i+2*a*need
  const tc=i<0||disc<0||i+Math.sqrt(disc)<=0?null:2*need/(i+Math.sqrt(disc))
  let status=reverse?'电流方向不符或死区内反向':available<need?'电荷不足':q.partial?'缺失低压段，无法判定':'达到模型电荷要求'
  return {...q,need,t,min:minAt(t),available,tc,requested:tc==null?null:tc+reserve,reverse,
    slack:tc==null?null:t-tc,currentMargin:i-minAt(t),ratio:available==null||q.partial?null:available/need,until:Number.isFinite(until)?until:null,status,
    sweep:Array.from({length:101},(_,j)=>{const u=t*(.25+1.75*j/100);return [u,minAt(u)]})}
 }
 return {sources,heat,zvs,interp}
})()
if(typeof module!=='undefined')module.exports=Physics

