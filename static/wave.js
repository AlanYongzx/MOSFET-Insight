'use strict'
function analyze3(t,i,v,g,threshold,limit,windowNs){
 const n=t.length
 if(n<2||[i,v,g].some(a=>a&&a.length!==n))throw Error('各通道长度须相同，至少两个采样点')
 if([t,i,v,g].some(a=>a&&!a.every(Number.isFinite)))throw Error('采样值超出可计算范围')
 if(![threshold,limit,windowNs].every(Number.isFinite)||limit<0||windowNs<=0)throw Error('请检查阈值与积分窗口')
 let square=0,peak=0,energy=0,maxStep=0
 const events=[],sum=new Float64Array(n)
 for(let j=0;j<n;j++){
  peak=Math.max(peak,Math.abs(i[j]))
  if(!j)continue
  const dt=t[j]-t[j-1]
  if(!(dt>0))throw Error('时间须严格递增，检查第 '+(j+1)+' 个点')
  maxStep=Math.max(maxStep,dt)
  square+=dt*(i[j]**2+i[j-1]**2)/2
  if(v)energy+=dt*(v[j]*i[j]+v[j-1]*i[j-1])/2
  sum[j]=energy
  if(!g||(g[j]>=threshold)===(g[j-1]>=threshold))continue
  const on=g[j]>=threshold,f=(threshold-g[j-1])/(g[j]-g[j-1])
  const mix=a=>a[j-1]+f*(a[j]-a[j-1])
  const residual=v?mix(v):null
  events.push({time:mix(t),edge:on?'开通':'关断',current:mix(i),residual,zvs:on&&v?Math.abs(residual)<=limit:null})
 }
 function cumulative(x){
  let a=0,b=n-1
  while(b-a>1){let m=(a+b)>>1;if(t[m]>x)b=m;else a=m}
  const p=v[a]*i[a],q=v[b]*i[b],dt=x-t[a]
  return sum[a]+dt*(p+(q-p)*dt/(t[b]-t[a])/2)
 }
 const half=windowNs*5e-10
 if(v)events.forEach((e,j)=>{
  const left=e.time-half,right=e.time+half
  if(left<t[0]||right>t[n-1]||events[j-1]?.time>e.time-2*half||events[j+1]?.time<e.time+2*half)return
  e.uJ=1e6*(cumulative(right)-cumulative(left))
 })
 const duration=t[n-1]-t[0],on=events.filter(e=>e.zvs!=null)
 if(!Number.isFinite(square/duration)||!Number.isFinite(energy/duration))throw Error('计算溢出，请检查数据单位和范围')
 return {events,rms:Math.sqrt(square/duration),peak,watts:v?energy/duration:null,maxStep,ratio:on.length?100*on.filter(e=>e.zvs).length/on.length:null}
}
if(typeof module!=='undefined')module.exports=analyze3
else $('#wave').onclick=()=>{tab=8;render()}
function waveView(){
 const area=el
 area.innerHTML=`<div class="panel lab"><div class="between"><h2>仿真波形 · 时域分析</h2><div><a href="/static/demo.csv" download>↓ 示例 CSV</a>　<a href="/static/demo.mat" download>↓ 示例 MAT</a></div></div>
 <p>选择 CSV、TSV 或 MATLAB v4–7.2 文件。支持实数向量与矩阵，每路一个向量，矩阵短维作为通道。仅在本机读取。</p>
 <input id="wf3" type="file" accept=".csv,.txt,.tsv,.mat"><div id="map3"></div><div id="stats3"></div></div>`
 const map=$('#map3'),stats=$('#stats3')
 $('#wf3').onchange=async e=>{
  const file=e.target.files[0];if(!file)return
  const form=new FormData();form.append('file',file)
  stats.replaceChildren();map.textContent='读取中…'
  try{
   const {names,columns}=await api('/wave',form)
   if(!map.isConnected||e.target.files[0]!==file)return
   const choices=names.map((name,i)=>[i,name])
   const units=(id,title,labels)=>options3(id,title,labels.map((s,i)=>[10**(-3*i),s]))
   map.innerHTML='<div class="fields">'+options3('tm','时间',choices)+units('tu','单位',['s','ms','μs','ns'])+options3('im','Id',choices)+units('iu','单位',['A','mA'])+options3('vm','Vds',[['','未选'],...choices])+options3('gm','Vgs',[['','未选'],...choices])+units('vu','Vds 单位',['V','mV'])+units('gu','Vgs 单位',['V','mV'])+'</div><div class="fields">'+field3('th3','门极判据 / V',5)+field3('lim3','残压阈值 / V',5)+field3('win3','事件全窗 / ns',100)+'<button id="we3">导出事件 CSV</button></div>'
   for(const [id,re,fallback] of [['tm',/^t($|_|\W)|time/i,0],['im',/^i($|_|\W)|^i_?d|current/i,1],['vm',/v_?ds|v\(d/i,''],['gm',/v_?gs|v\(g/i,'']]){
    const j=names.findIndex(s=>re.test(s));$('#'+id).value=j<0?fallback:j
   }
   const mapping={tm:['tu',['s','ms','us','ns']],im:['iu',['a','ma']],vm:['vu',['v','mv']],gm:['gu',['v','mv']]}
   function detectUnits(id){
    const [uid,us]=mapping[id]
    const label=val3(id)===''?'':names[+val3(id)]
    const suffix=label.toLowerCase().replace(/[µμ]/g,'u').match(/(?:^|[\s_(/\[])([a-z]+)\s*[\])]?\s*$/)?.[1]
    $('#'+uid).selectedIndex=Math.max(0,us.indexOf(suffix))
   }
   for(const id of Object.keys(mapping))detectUnits(id)
   map.insertAdjacentHTML('beforeend','<small>已按列名中的常用单位预选。未标明时默认 s、A、V，切换通道后请核对各单位。</small>')
   function calculate(){
    $('#we3').disabled=true
    try{
     const ids=['tm','im','vm','gm'].map(val3).filter(s=>s!=='')
     if(new Set(ids).size!==ids.length)throw Error('请给每个信号选择不同的列')
     const col=(id,u)=>val3(id)===''?null:columns[+val3(id)].map(x=>x*+val3(u))
     const t=col('tm','tu'),i=col('im','iu'),v=col('vm','vu'),g=col('gm','gu')
     const a=analyze3(t,i,v,g,num3('th3'),num3('lim3'),num3('win3'))
     const cards=[['Id RMS','A',a.rms],['|Id| 峰值','A',a.peak],['平均 Vds·Id','W',a.watts],['低残压开通','%',a.ratio]]
     const labels=['时间 / μs','事件','Id / A','Vds / V','低残压','窗口 / μJ']
     const rows=a.events.map(s=>[s.time*1e6,s.edge,s.current,s.residual,s.zvs==null?'—':s.zvs?'是':'否',s.uJ])
     stats.innerHTML='<div class="metrics">'+cards.map(([name,u,x])=>'<button disabled>'+name+'<br><strong>'+pretty3(x)+'</strong> '+u+'</button>').join('')+'</div><p>'+t.length+' 点 · 最大间隔 '+pretty3(a.maxStep*1e9)+' ns · '+rows.length+' 次边沿。'+(a.maxStep*1e9>num3('win3')/5?' <b class="bad">采样可能过稀，请核对边沿。</b>':'')+'</p><div id="traces3"></div><p>按门极阈值交点插值，开通瞬间 |Vds| 与阈值比较，仅作 ZVS 初筛。积分使用有符号 Vds·Id，窗口以边沿为中心，越界或重叠留空。端口功率不等于器件发热。表格显示前 200 次，导出含全部事件。</p><div class="scroll"><table><thead><tr>'+labels.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.slice(0,200).map(row=>'<tr>'+row.map(x=>'<td>'+(typeof x==='string'?x:pretty3(x))+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
     for(const [label,signal] of [['Id / A',i],['Vds / V',v],['Vgs / V',g]]){
      if(!signal)continue
      const points=[],step=Math.ceil(t.length/1400)
      for(let j=0;j<t.length;j+=step){
       let lo=j,hi=j
       for(let k=j;k<Math.min(j+step,t.length);k++){if(signal[k]<signal[lo])lo=k;if(signal[k]>signal[hi])hi=k}
       for(const k of lo===hi?[lo]:[lo,hi].sort((a,b)=>a-b))points.push([t[k]*1e6,signal[k]])
      }
      const node=document.createElement('div');$('#traces3').append(node);draw3(node,[[label,points]],null,'μs')
     }
     $('#we3').disabled=!rows.length;$('#we3').onclick=()=>download3('events',[labels,...rows])
    }catch(err){stats.textContent=err.message}
   }
   map.oninput=e=>{if(Object.hasOwn(mapping,e.target.id))detectUnits(e.target.id);calculate()};calculate()
  }catch(err){if(e.target.files[0]===file)map.textContent=err.message}
 }
}
