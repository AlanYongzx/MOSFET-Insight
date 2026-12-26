'use strict';
const sync=new BroadcastChannel('insight-library')
function forget(id){
 for(const key of ['point-','heat-','zvs-'])localStorage.removeItem(key+id)
 try{localStorage.removeItem(draftKey310(id))}catch{}
 chosen.delete(id);docs=docs.filter(o=>o.id!==id)
 modal.close();modal.replaceChildren()
 if(d?.id===id)select(docs[0]);else render()
}
sync.onmessage=e=>forget(e.data)
function confirmRemove(o){
 modal.innerHTML='<div class="pad confirm"><h2>从器件库删除 '+esc(o.name)+'？</h2><p>将移除本地 PDF 副本、参数与修订、曲线缓存，并清除当前浏览器的该器件工况。原始资料和已导出的文件会保留。重新导入需再次解析。</p><div class="actions"><button id="cancel">取消</button><button class="danger" id="removeNow">删除并清理缓存</button></div><p id="failure" class="bad"></p></div>'
 modal.showModal();$('#cancel').onclick=()=>modal.close()
 $('#removeNow').onclick=async()=>{
  $('#removeNow').disabled=true
  try{await api('/api/'+o.id+'/remove',{version:o.version});forget(o.id);sync.postMessage(o.id);toast(o.name+' 已删除')}
  catch(e){if($('#failure')){$('#failure').textContent=e.message;$('#removeNow').disabled=false}}
 }
}
const fmt=v=>String(+Number(v).toPrecision(5))
function curveName(r){return (r.base>0?'Δ':'')+r.k}
function csv(series){
 const rows=[['device','parameter','grade','method','page','figure','condition','x_unit','y_unit','base_V','x','y','raw_y','flagged','support']]
 for(const r of series)for(const [i,[x,y]] of r.points.entries())rows.push([d.name,curveName(r),r.grade,r.method,r.p,r.fig,r.note,r.k==='RDS(on)'?'°C':'V',r.unit,r.base??'',x,y,r.raw?.[i]?.[1]??y,Number(!!r.changes?.includes(i)),r.support??''])
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(a=>a.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
 link.download=d.name+'-curves.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
async function curveView(){
 const area=$('#view')
 area.innerHTML='<div class="panel empty">正在从本地 PDF 追踪图线…</div>'
 let data
 try{data=await curvesOrManual310(d.id)}catch(e){failure310(area,e.message);return}
 if(!area.isConnected)return
 const suggestions=data.suggestions||[]
 const extra=data.extra310||[],all=[...data.series,...suggestions,...data.estimates,...extra],keys=[...new Set(['RDS(on)','Coss','Qoss','Eoss',...extra.map(r=>r.k)])]
 const preferred=all.find(r=>window.jump310&&r.custom===window.jump310)
 window.jump310=null
 if(!all.length){area.innerHTML='<div class="panel pad"><h2>此版式尚未校准</h2><p>请进入「曲线标定」，选择图页并标记坐标范围与曲线锚点。</p></div>';if(data.errors?.length)area.insertAdjacentHTML('beforeend','<p class="bad">'+esc(data.errors.join(' · '))+'</p>');pageHints31(area,data);if(!data.manualOnly)physics33(area,data);area.querySelector('h2').insertAdjacentHTML('afterend','<button data-tab="7">手动标定曲线</button>');return}
 area.innerHTML='<div class="panel"><div class="bar"><div id="kinds"></div><button id="csv">↓ 曲线 CSV</button></div><div class="plotBody"><div class="between"><select id="series"></select><button id="jump" class="compact"></button></div><div id="chart"></div><div class="readout"><label id="xname" for="x"></label><input id="x" type="number" step="any"><span>→</span><strong id="answer"></strong></div><p id="warning"></p><details class="proof" open><summary>原图核对与轨迹叠加</summary><div id="overlay"></div></details><div class="notice">自动图框、轴限与分支均需核对。图例遮挡与网格交叉处有插值，建议对照原图。只在已提取范围内读数，曲线不等于保证限值。</div></div></div><p>'+esc(data.errors.join(' · '))+'</p>'
 pageHints31(area,data)
 if(!data.manualOnly)physics33(area,data)
 else area.insertAdjacentHTML('afterbegin','<div class="ux310">自动结果暂不可用，已加载手动曲线。<button data-tab="7">继续标定</button></div>')
 $('#csv').hidden=!all.some(v=>!v.xname);$('#csv').textContent='基础曲线 CSV';$('#csv').onclick=()=>csv(all.filter(v=>!v.xname))
 function pick(k){
  $('#kinds').innerHTML=keys.map(z=>'<button data-kind="'+z+'" '+(!all.some(a=>a.k===z)?'disabled':'')+' class="'+(k==z?'primary':'')+'">'+(z==='Custom'?'自定义':z)+'</button>').join('')
  const a=all.filter(r=>r.k===k)
  $('#series').innerHTML=a.map((r,i)=>'<option value="'+i+'">'+'['+(r.grade||'标定')+'] '+esc(r.title||curveName(r))+'　'+r.method+' · '+esc(r.note)+'</option>').join('')
  $('#series').onchange=()=>plot(a[+$('#series').value],suggestions[a[+$('#series').value].parent]||all.find(x=>x.k==='Coss'&&x.custom===a[+$('#series').value].custom))
  $('#series').value=String(Math.max(0,a.indexOf(preferred)));$('#series').onchange()
 }
 $('#kinds').onclick=e=>{if(e.target.dataset.kind)pick(e.target.dataset.kind)}
 const requested=window.jumpKind310;window.jumpKind310=null
 pick(preferred?.k||(all.some(r=>r.k===requested)?requested:all[0].k))
}
function relative(x,a,b,log){if(a===b)return .5;return log?Math.log(x/a)/Math.log(b/a):(x-a)/(b-a)}
function overlay(r){
 const [l,t,right,b]=r.box,[xmin,xmax,ymin,ymax]=r.axes
 const [w,h]=r.size,src='/doc/'+d.id+'/'+r.p
 const path=r.points.map(([x,y])=>[l+(right-l)*relative(x,xmin,xmax,r.logs.includes('x')),b-(b-t)*relative(y,ymin,ymax,r.logs.includes('y'))].join(',')).join(' ')
 $('#overlay').innerHTML='<svg viewBox="'+[l-40,t-14,right-l+56,b-t+46].join(' ')+'"><defs><clipPath id="crop"><rect x="'+(l-40)+'" y="'+(t-14)+'" width="'+(right-l+56)+'" height="'+(b-t+46)+'"/></clipPath></defs><image clip-path="url(#crop)" href="'+src+'" width="'+w+'" height="'+h+'"/><polyline fill="none" stroke="#e35320" opacity=".8" stroke-width="1.35" points="'+path+'"/></svg><div><h2>图 '+r.fig+' · '+r.k+'</h2><p>'+esc(r.note)+'</p><label><input type="checkbox" checked id="trace"> 叠加提取线</label><p>横轴'+(r.logs.includes('x')?'对数':'线性')+' · 纵轴'+(r.logs.includes('y')?'对数':'线性')+'</p></div>'
 if(r.changes?.length){
  const coords=path.split(' ')
  $('#overlay svg').insertAdjacentHTML('beforeend',r.changes.map(i=>{
   const [x,y]=coords[i].split(',')
   return '<circle fill="#9d29b4" cx="'+x+'" cy="'+y+'" r="1.25"/>'
  }).join(''))
  $('#overlay div').insertAdjacentHTML('beforeend','<p>紫点标记可疑位置</p>')
 }
 $('#trace').onchange=e=>document.querySelectorAll('#overlay polyline,#overlay circle').forEach(el=>el.style.visibility=e.target.checked?'visible':'hidden')
}
function plot(r,currentCap,raw=false){
 $('#extraExport310')?.remove()
 if(r.xname){
  $('#chart').insertAdjacentHTML('beforebegin','<div class="tools3" id="extraExport310"><strong>'+esc(r.title)+'</strong><button id="csv310">导出 CSV</button><button id="xlsx310">导出 Excel</button><button id="editExtra310">返回标定</button></div>')
  for(const format of ['csv','xlsx'])$('#'+format+'310').onclick=()=>{
   const a=document.createElement('a');a.href='/extra310/'+d.id+'/'+r.custom+'/'+format;a.download='';a.click()
  }
  $('#editExtra310').onclick=()=>{window.reopen310=r.custom;tab=7;render()}
 }
 $('#review35')?.remove();if(!r.xname)review35($('#series').parentElement,r,d.id)
 $('#repair32')?.remove()
 if(r.raw){
  const source=r
  if(raw)r={...r,points:r.raw,check:null}
  $('#chart').insertAdjacentHTML('beforebegin','<div class="tools3" id="repair32"><b>'+esc(r.calibration||'框选')+' · 像素支持 '+Math.round(100*r.support)+'% · '+r.changes.length+' 个可疑点</b><button id="raw32">'+(raw?'恢复处理结果':'查看原始轨迹')+'</button></div>')
  $('#raw32').onclick=()=>plot(source,currentCap,!raw)
 }
 $('#review31')?.remove()
 if(r.method.startsWith('自动识别')){
  const c=r.check
  const msg=c?'抽查 '+fmt(c.x)+(r.k==='Coss'?' V':' °C')+'，参考 '+fmt(c.ref)+'，读数 '+fmt(c.value)+'，偏差 '+fmt(c.error)+'%':r.k==='RDS(on)'?'尚无可匹配的独立数值，需人工检查':'请查看输出特性校验，核对原图后另存'
  $('#chart').insertAdjacentHTML('beforebegin','<div class="tools3" id="review31"><b class="'+(c?.error>15?'bad':'')+'">'+msg+'</b><button class="primary3" id="edit31">带入标定页核对</button></div>')
  $('#edit31').onclick=()=>review31(r)
 }
 const a=r.points,lo=a[0][0],hi=a.at(-1)[0],ys=a.map(p=>p[1]),min=Math.min(...ys),max=Math.max(...ys)
 const deg=r.k==='RDS(on)',xunit=r.xunit||(deg?'°C':'V'),xu=r.xname?r.xname+' / '+xunit:deg?(r.note.includes('壳温')?'TC / °C':'温度 / °C'):'VDS / V'
 const logX=r.logs.includes('x'),logY=r.logs.includes('y')
 const xx=v=>76+752*relative(v,lo,hi,logX),yy=v=>259-223*relative(v,min,max,logY)
 const tick=(l,h,n,log)=>log?l*(h/l)**n:l+(h-l)*n
 let grid=''
 for(let i=0;i<6;i++){
  const x=tick(lo,hi,i/5,logX),y=tick(min,max,i/5,logY)
  grid+='<path d="M76 '+yy(y)+'H828M'+xx(x)+' 36V259" stroke="#dfebef"/><text x="66" y="'+(yy(y)+5)+'" text-anchor="end">'+(+y.toPrecision(4))+'</text><text x="'+xx(x)+'" y="280" text-anchor="middle">'+(+x.toPrecision(4))+'</text>'
 }
 $('#chart').innerHTML='<svg viewBox="0 0 880 312" role="img" aria-label="'+r.k+' 特性曲线"><text x="76" y="20">'+esc(r.yname||curveName(r))+' / '+esc(r.unit)+'</text>'+grid+'<polyline points="'+a.map(([x,y])=>xx(x)+','+yy(y)).join(' ')+'" stroke="#007d6c" stroke-width="2.8" fill="none"/><text x="450" y="307" text-anchor="middle">'+esc(xu)+'</text><g id="cross"><path fill="none" stroke="#397986" stroke-dasharray="4 3"/><circle fill="#007d6c" stroke="white" stroke-width="2" r="6"/></g></svg>'
 $('#jump').textContent='P. '+r.p+' · 图 '+r.fig+' ↗'
 $('#jump').onclick=()=>{page=r.p;tab=2;render()}
 $('#xname').textContent=xu
 const input=$('#x')
 input.min=lo;input.max=hi
 const fromC=r.base!=null
 $('#warning').textContent=(fromC?(r.base>0?'仅显示 '+fmt(r.base)+' V 起的区间增量，低压段未计入，不能当作总量。':'从 0 V 起按 Coss 分段线性积分估算。')+(r.k==='Qoss'?' ΔQ = ∫ Coss dV。':' ΔE = ∫ V Coss dV。')+' 下方核对积分所用的 Coss。':(r.method.startsWith('自动识别')?'候选线尚未进入工程计算。核对单位、曲线分支和条件后另存。':r.xname?'用户标定，仅供读数与导出。':r.unit==='×'?'相对于 25 °C 的归一化倍数，不是 mΩ。':r.custom?'用户标定，请核对原图。':'直接读取厂家曲线。'))+'  范围 '+fmt(lo)+' – '+fmt(hi)+' '+xunit+'，共 '+a.length+' 点。'
 overlay(fromC?currentCap:r)
 function read(){
  const v=input.valueAsNumber,ok=v>=lo&&v<=hi
  $('#cross').style.display=ok?'':'none'
  if(!ok){$('#answer').textContent='超出曲线范围';return}
  let j=1;while(j<a.length-1&&a[j][0]<v)j++
  const [x0,y0]=a[j-1],[x1,y1]=a[j],q=r.xname?tick(y0,y1,relative(v,x0,x1,logX),logY):y0+(y1-y0)*(v-x0)/(x1-x0)
  $('#answer').textContent=(r.yname||curveName(r))+' ≈ '+(+q.toPrecision(4))+' '+r.unit
  $('#cross path').setAttribute('d','M76 '+yy(q)+'H'+xx(v)+'V259')
  $('#cross circle').setAttribute('cx',xx(v));$('#cross circle').setAttribute('cy',yy(q))
 }
 input.oninput=read;input.value=r.xname?tick(lo,hi,.5,logX):deg?25:Math.round((hi+lo)/2);read()
 const svg=$('#chart svg')
 const dot=svg.querySelector('#cross circle')
 const local=e=>new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse())
 svg.style.cssText='cursor:grab;touch-action:pan-y;user-select:none'
 svg.insertAdjacentHTML('beforeend','<text x="828" y="20" text-anchor="end">按住拖动读数 · 松开固定</text>')
 let drag=null
 svg.onpointerdown=e=>{
  if(drag||!e.isPrimary||e.button!==0)return
  const {x,y}=local(e)
  const dx=x-dot.cx.baseVal.value,dy=y-dot.cy.baseVal.value
  const near=dot.parentNode.style.display!=='none'&&Math.hypot(dx,dy)<=14
  if(!near&&(x<76||x>828||y<36||y>259))return
  svg.setPointerCapture(e.pointerId)
  drag={id:e.pointerId,start:e.clientX,offset:near?dx:0,moved:false}
  svg.style.cursor='grabbing'
 }
 function release(e){
  if(drag?.id!==e.pointerId)return
  drag=null
  svg.style.cursor='grab'
  if(svg.hasPointerCapture(e.pointerId))svg.releasePointerCapture(e.pointerId)
 }
 svg.onpointerup=svg.onpointercancel=svg.onlostpointercapture=release
 svg.onpointermove=e=>{
  if(drag?.id!==e.pointerId)return
  if(!(e.buttons&1))return release(e)
  if(!drag.moved&&Math.abs(e.clientX-drag.start)<3)return
  drag.moved=true
  const f=(local(e).x-drag.offset-76)/752
  input.value=f<=0?lo:f>=1?hi:Math.min(hi,Math.max(lo,+fmt(tick(lo,hi,f,logX))))
  read()
 }
}

function pageHints31(area,data){
 const pages=data.pages||[],suggestions=data.suggestions||[]
 if(!pages.length&&!suggestions.length)return
 area.insertAdjacentHTML('afterbegin','<div class="panel lab"><div class="between"><h2>自动识别 · '+suggestions.length+' 条候选</h2><button data-tab="7">手动标定</button></div><p>下方可核对候选轨迹。页码按钮仅表示发现关键词，可跳转标定。候选包含在曲线 CSV 中，另存前不参与工程计算。</p><div id="hints31">'+pages.map(([p,keys])=>'<button data-p="'+p+'">P.'+p+' · '+keys.join(' / ')+'</button>').join(' ')+'</div></div>')
 $('#hints31').onclick=e=>{if(e.target.dataset.p){window.pending31={p:+e.target.dataset.p};tab=7;render()}}
}
function review31(r){
 const [l,t,right,b]=r.box,[w,h]=r.size,[a,z,m,n]=r.axes
 const l0=a<0&&r.k!=='RDS(on)'?l+(right-l)*relative(0,a,z,false):l
 const b0=m<0?b-(b-t)*relative(0,m,n,false):b
 const xy=[[l0/w,b0/h],[right/w,t/h]]
 const step=Math.max(1,Math.ceil(r.points.length/420))
 const used=new Set()
 r.points.forEach(([x,y],j)=>{
  if(j%step&&j!==r.points.length-1)return
  const X=(l+(right-l)*relative(x,a,z,r.logs.includes('x')))/w
  const Y=(b-(b-t)*relative(y,m,n,r.logs.includes('y')))/h
  const col=Math.round(X*(Math.ceil(w*Math.min(2.4,2600/Math.max(w,h)))-1))
  if(used.has(col))return
  used.add(col);xy.push([X,Y])
 })
 window.pending31={xy,kind:r.k+'|'+r.unit,logs:r.logs,p:r.p,source:r,
  note:r.note.includes('壳温')?'壳温 TC · 请核对':r.k==='RDS(on)'?r.note:'',axes:[r.k==='RDS(on)'?a:Math.max(a,0),z,Math.max(m,0),n]}
 tab=7;render()
}
function physics33(area,data){
 const checks=data.physics,counts=data.outputCounts
 const rows=checks.map(c=>[c.test,'P.'+c.src+' → P.'+c.dst,c.lo===c.hi?fmt(c.hi):fmt(c.lo)+' – '+fmt(c.hi),fmt(c.calc),fmt(c.ref),c.unit,fmt(c.error)+'%',c.peak==null?'—':fmt(c.peak)+'%',c.flag?'复核':'范围内'])
 const heads=['校验','来源','VDS / V','计算或读图','参考','单位','终点偏差','峰值偏差','提示']
 const flags=checks.filter(c=>c.flag).length
 const chart=checks.filter(c=>c.samples)
 const labels=['Coss','Qoss','Eoss'].map(k=>[k,counts[k]]).map(([k,v])=>k+' '+(v?'原图轨迹 × '+v:data.estimates.some(s=>s.k===k)?'仅积分':d.items.some(i=>i.k===k)?'有表值，未提取曲线':'未提取曲线')).join('　')
 area.insertAdjacentHTML('afterbegin','<section class="panel lab" id="phys33"><div class="between"><h2>输出特性校验</h2><button data-tab="9">低压重建与换流 ↗</button><button id="export33">↓ 校验 CSV</button></div><p>'+labels+'</p><details '+(flags?'open':'')+'><summary class="'+(flags?'bad':'')+'">'+(checks.length?checks.length+' 项对照 · '+flags+' 项偏差超 15%':'没有可对照的曲线或同工况表值。可在曲线标定中补充原图轨迹。')+'</summary><div style="overflow:auto"><table style="white-space:nowrap"><thead><tr>'+heads.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,i)=>'<tr class="'+(checks[i].flag?'bad':'')+'">'+r.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div><div id="pair33"></div><p>ΔQ = ∫ C dV　·　ΔE = ∫ V C dV = ∫ V dQ。只比较原图共同电压区间内的增量。峰值偏差按参考总增量归一化。15% 为复核提示，工况可能不同，请对照原图。积分曲线与用户另存曲线不作为独立参考。</p></details></section>')
 $('#export33').disabled=!checks.length
 $('#export33').onclick=()=>download3(d.name+'-physics',[heads,...rows,[],['校验','VDS / V','积分增量','参考增量','单位'],...chart.flatMap(c=>c.samples.map(a=>[c.test,...a,c.unit]))])
 if(!chart.length)return
 $('#pair33').innerHTML='<select id="rel33">'+chart.map((c,i)=>'<option value="'+i+'">'+c.test+' · P.'+c.src+' → P.'+c.dst+'</option>').join('')+'</select><div id="pairplot33"></div>'
 function draw(){
  const c=chart[+$('#rel33').value],a=c.samples
  const max=Math.max(...a.flatMap(v=>v.slice(1)))
  const line=(i,color)=>'<polyline points="'+a.map(([v,x,y])=>[68+600*(v-c.lo)/(c.hi-c.lo),166-128*(i===1?x:y)/max].join(',')).join(' ')+'" stroke="'+color+'" stroke-width="2.5" '+(i===2?'stroke-dasharray="6 4"':'')+' fill="none"/>'
  $('#pairplot33').innerHTML='<svg style="width:100%;max-width:780px;font-size:13px" viewBox="0 0 740 200" role="img" aria-label="积分增量和原图增量"><text x="68" y="21" fill="#007d6c">积分增量 / '+c.unit+'</text><text x="224" y="21" fill="#b95913">原图增量（虚线）</text><path d="M68 38H668M68 102H668M68 166H668" stroke="#cfdddf"/><text x="60" y="43" text-anchor="end">'+fmt(max)+'</text><text x="60" y="169" text-anchor="end">0</text><text x="68" y="188">'+fmt(c.lo)+' V</text><text x="668" y="188" text-anchor="end">'+fmt(c.hi)+' V</text>'+line(1,'#007d6c')+line(2,'#d46820')+'</svg>'
 }
 $('#rel33').onchange=draw;draw()
}
