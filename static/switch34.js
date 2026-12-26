'use strict'
function graph34(lines,xlabel,ylabel,marker=null,tight=false){
 const pts=lines.flatMap(l=>l.points)
 const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1])
 const lo=Math.min(...xs),hi=Math.max(...xs),bottom=tight?Math.min(...ys):Math.min(...ys,0),top=tight?Math.max(...ys):Math.max(...ys,0)
 const X=v=>70+494*(v-lo)/(hi-lo||1),Y=v=>201-163*(v-bottom)/(top-bottom||1)
 let svg=`<svg viewBox="0 0 606 253" role="img" aria-label="${ylabel}"><text x="12" y="18">${ylabel}</text>`
 for(let j=0;j<=4;j++){
  const x=lo+j*(hi-lo)/4,y=bottom+j*(top-bottom)/4
  svg+=`<path stroke="#dce8ee" d="M70 ${Y(y)}H564M${X(x)} 38V201"/><text x="62" y="${Y(y)+4}" text-anchor="end">${+y.toPrecision(4)}</text><text x="${X(x)}" y="220" text-anchor="middle">${+x.toPrecision(4)}</text>`
 }
 for(const l of lines)svg+=`<polyline fill="none" stroke="${l.color}" stroke-width="2.6" points="${l.points.map(([x,y])=>X(x)+','+Y(y)).join(' ')}"/>`
 if(marker!=null&&marker<=hi)svg+=`<path stroke="#943c83" stroke-width="2" stroke-dasharray="4 4" d="M${X(marker)} 37V201"/>`
 return svg+`<text x="315" y="246" text-anchor="middle">${xlabel}</text></svg>`
}
async function switchView34(){
 const area=$('#view'),device=d
 area.innerHTML='<div class="panel lab">读取 Coss 轨迹与诊断…</div>'
 let data
 try{data=await curvesOrManual310(device.id)}catch(e){failure310(area,e.message);return}
 if(!area.isConnected)return
 const src=[...data.series,...data.suggestions].filter(s=>s.k==='Coss'&&s.unit==='pF')
 if(!src.length){
  area.innerHTML='<div class="panel lab"><h2>缺少 Coss 原图轨迹</h2><p>单个电容值不能确定低压段曲线。请先标定 Coss 并保存，再进行换流分析。</p><button data-tab="7">进入曲线标定</button></div>'
  return
 }
 const num=(v,u='')=>v==null?'—':fmt(v)+u
 area.innerHTML=`<section class="panel lab nl34"><div class="between"><h2>低压段与原图诊断</h2><button data-tab="4">核对原图 ↗</button></div>
 <div class="fields">${options3('source34','Coss 数据源',src.map((s,i)=>[i,'P.'+s.p+' · '+s.method+' · '+s.note]))}</div><div id="diag34"></div><div id="fit35"></div></section>
 <section class="panel lab nl34"><div class="between"><h2>非线性半桥换流</h2><button id="export34" disabled>↓ 波形 CSV</button></div>
 <p>等效电压源经 L 接入桥臂中点，流入节点为正。上下管同型号。请填写单次死区内的等效工况，默认值仅作演示。</p>
 <div class="fields">${options3('edge34','换流方向',[['rise','上升 · 开通上管'],['fall','下降 · 开通下管']])}
 ${field3('bus34','母线电压 / V',100)}${field3('drive34','电感另一端电压 / V',50)}${field3('current34','初始电流 / A',5)}
 ${field3('L34','换流电感 / μH',10)}${field3('dead34','有效死区 / ns',150)}${field3('cp34','附加节点电容 / pF',50)}${field3('N34','每侧并联数',1)}</div>
 <div id="guard35"></div><div id="allow34"></div><button id="solve34" class="primary3">计算换流过程</button><div id="result34" aria-live="polite"></div>
 <details><summary>模型、符号与适用范围</summary><p>CΣ(v) = N [Coss(v) + Coss(Vbus − v)] + Cp。dv/dt = i/CΣ，L di/dt = Vs − v。按电容折点分段积分能量，再对时间做高斯求积。到轨后按理想二极管钳位，电流反向即结束。首次反向后的振荡或回弹不在模型内。忽略器件压降、反向恢复、损耗和其他桥臂的同步切换。不能据此直接设定硬件死区。</p></details></section>`
 let revision=0,latest
 function invalidate(){
  revision++;latest=null
  $('#result34').replaceChildren();$('#export34').disabled=true
 }
 function show(){
  invalidate()
  const index=+val3('source34'),info=data.diagnostics[index],s=src[index]
  $('#solve34').disabled=!!info.error
  $('#allow34').innerHTML='';$('#fit35').innerHTML=''
  if(info.error){$('#diag34').textContent=info.error;return}
  const m=info.meta
  safety35(info,data.limits);fit35(device,index)
  const bus=+Math.min(400,.75*info.limit).toPrecision(4)
  $('#bus34').value=bus;$('#drive34').value=bus/2
  $('#diag34').innerHTML=`<p>${grade35(info.grade)} 原图范围 <b>${num(m.gap)} – ${num(info.limit)} V</b>　·　${m.mode}　·　${info.review?'建议复核':'未触发复核阈值'}</p>`+
   info.issues.map(a=>`<div class="issue34 ${a.level==='复核'?'attention34':''}"><b>${esc(a.level)} · ${esc(a.title)}</b>　${esc(a.advice)}</div>`).join('')
  for(const z of info.references){
   $('#diag34').insertAdjacentHTML('beforeend','<p>补段积分 Qoss @ '+num(z.voltage,' V')+'　'+num(z.calc,' nC')+'　·　第 '+z.page+' 页典型值 '+num(z.ref,' nC')+'　·　偏差 '+num(z.error,'%')+'（未参与拟合）</p>')
  }
  if(m.gap){
   const lines=[['#76889b',2],['#cd701f',3],['#007d6c',1]].map(([color,i])=>({color,points:m.points.map(p=>[p[0],p[i]])}))
   $('#diag34').insertAdjacentHTML('beforeend',`<div class="plots34"><div>${graph34(lines,'VDS / V','低压 Coss / pF')}<small>灰色 · 恒值　绿色 · 拟合　橙色 · 陡升假设</small></div>
   <div><h3>补段贡献 · 单管</h3><p>ΔQ　<b>${num(m.q,' nC')}</b><br>ΔE　<b>${num(m.e,' μJ')}</b><br>三种假设的电荷范围　${num(m.qRange[0])} – ${num(m.qRange[1])} nC</p>
   <small>C(V) = C首 × [(V首 + b)/(V + b)]ᵐ，b = ${num(m.offset)} V，m = ${num(m.power)}。最高限为首点的 3 倍。情景范围仅表示模型敏感性。</small></div></div>`)
  }
  $('#allow34').innerHTML=(s.method.startsWith('自动')?'<label><input id="confirm34" type="checkbox"> 已核对候选轨迹，允许本页试算</label>':'')+(m.gap?'<label><input id="estimate34" type="checkbox"> 使用估算的低压段，保留原图数据</label>':'')
  if(info.grade==='E')$('#allow34').insertAdjacentHTML('beforeend','<label class="bad"><input id="ack35" type="checkbox"> 了解 E 级异常，仅作探索性试算</label>')
 }
 $('#source34').onchange=show
 area.oninput=()=>invalidate()
 $('#edge34').onchange=()=>{$('#current34').value=Math.abs(num3('current34'))*(val3('edge34')==='fall'?-1:1);invalidate()}
 $('#solve34').onclick=async()=>{
  invalidate()
  const token=revision,index=+val3('source34'),info=data.diagnostics[index]
  const o={index,direction:val3('edge34'),confirm:!!$('#confirm34')?.checked,estimate:!!$('#estimate34')?.checked,custom:src[index].custom||0}
  for(const key of ['bus','drive','current','L','dead','cp','N'])o[key]=num3(key+'34')
  options35(o,info)
  const box=$('#result34')
  box.textContent='求解中…'
  try{
   const r=await api('/switch/'+device.id,o)
   if(!area.isConnected||token!==revision)return
   latest={o,r};$('#export34').disabled=false
   const items=[['首次到轨',num(r.hit,' ns')],['钳位结束',r.hit!=null&&r.hold==null?'模型内持续':num(r.hold,' ns')],['开通时残压',num(r.residual,' V')],['到轨门槛 |I₀|',num(r.minArrival,' A')]]
   const plots=[['节点电压 / V','#007d6c',1],['电感电流 / A','#315a9c',2]].map(([label,color,j])=>graph34([{color,points:r.trace.map(p=>[p[0],p[j]])}],'时间 / ns',label,o.dead)).join('')
   box.innerHTML=`<h3>${info.review?'待复核 · ':''}${r.status}　<small>所需节点电荷 ${num(r.required,' nC')}</small></h3>
   <div class="cards34">${items.map(([t,v])=>'<div>'+t+'<strong>'+v+'</strong></div>').join('')}</div>
   <p>到轨门槛只要求在死区内到达目标电压。${r.turn!=null?'首次电流过零在 '+num(r.turn,' ns')+'。':''}${r.residual==null?'求解已在反向边界终止，开通时残压未知。':'紫色虚线标记死区终点。'}</p>
   <div class="plots34">${plots}</div>`
   if(r.scenarios.length)box.insertAdjacentHTML('beforeend','<div style="overflow:auto"><table><tr><th>低压假设</th><th>节点电荷 / nC</th><th>到轨 / ns</th><th>状态</th></tr>'+r.scenarios.map((z,i)=>'<tr><td>'+['恒值','局部拟合','陡升'][i]+'</td><td>'+num(z.required)+'</td><td>'+num(z.hit)+'</td><td>'+z.status+'</td></tr>').join('')+'</table></div>'+(new Set(r.scenarios.map(z=>z.status)).size>1?'<p class="attention34">不同补段假设改变了结论，请补测低压区。</p>':''))
   analysis35(box,r,o)
  }catch(e){if(token===revision)box.textContent=e.message}
 }
 $('#export34').onclick=()=>{
  if(!latest)return
  const {o,r}=latest
  download3(device.name+'-transition',[['PDF SHA256',device.id],['source',src[o.index].method,src[o.index].p],...Object.entries(o).filter(x=>x[0]!=='mc'),...Object.entries(o.mc||{}).map(([k,v])=>['mc_'+k,v]),['grade',data.diagnostics[o.index].grade],['margin_V',r.guard.margin],['unchecked',r.guard.unknown.join(' / ')],['status',r.status],['hit_ns',r.hit],['hold_end_ns',r.hold],['time_ns','node_V','inductor_A','target_Vds_V'],...r.trace,[],['original_model_low_V','original_model_estimated_pF','constant_pF','steep_pF'],...data.diagnostics[o.index].meta.points,[],['bus_V','initial_A','L_uH','dead_ns','C_factor','status','hit_ns'],...(r.mc?.trials||[])])
 }
 show()
}
