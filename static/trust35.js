'use strict'
const gradeNames35={A:'人工确认且有交叉证据',B:'通过交叉对照，待人工确认',C:'缺少可比参考',D:'积分或拟合推算',E:'冲突或风险，优先复核'}
const grade35=g=>g?`<span class="rank35 r${g}" title="${gradeNames35[g]}">${g}</span>`:''
function review35(area,obj,id){
 if(!obj||!['A','B'].includes(obj.grade))return
 const b=document.createElement('button')
 b.type='button';b.id='review35'
 b.textContent=obj.grade==='A'?'撤销人工确认':'已核对原图与工况，确认'
 b.onclick=async()=>{
  try{
   await api('/review/'+id,{stamp:obj.stamp,confirmed:obj.grade!=='A'})
   if(d.id===id){if(modal.open)modal.close();render()}
  }catch(e){toast(e.message)}
 }
 area.appendChild(b)
}
async function evidence35(){
 const updateRecognition=recognition310(d)
 const area=$('#view'),device=d
 area.insertAdjacentHTML('beforeend',`<details class="panel lab" id="evidence35"><summary>可信度说明 · 修订记录与工况迁移</summary>
 <p>${Object.entries(gradeNames35).map(([g,s])=>grade35(g)+s).join('　')}</p>
 <p>评级针对当前数据。自动候选和拟合数据不会自动替换设计输入。缺少额定值时请查阅原文。</p>
 <div id="versions35"></div><label>导入同型号旧版热设计或 ZVS 计算记录 JSON　<input type="file" id="restore35" accept=".json"></label><p id="restored35"></p></details>`)
 $('#restore35').onchange=async e=>{
  const file=e.target.files[0];if(!file)return
  try{
   const a=JSON.parse(await file.text())
   if(a.sha256!==device.id||!a.input||!['steady thermal','ZVS charge screen'].includes(a.analysis))throw Error('请选择本 PDF 的热设计或 ZVS 记录')
   const heat=a.analysis==='steady thermal',key=(heat?'heat-':'zvs-')+device.id
   const allowed=heat?['rms','ref','other','jc','cs','sa']:['bus','dead','reserve','current','slope','parallel','cp']
   const point=Object.fromEntries(allowed.filter(k=>Number.isFinite(a.input[k])).map(k=>[k,a.input[k]]))
   if(!Object.keys(point).length)throw Error('记录没有可恢复的工况参数')
   if(localStorage.getItem(key)&&!confirm('覆盖本浏览器该器件已保存的工况？'))return
   if(heat&&['ambient','case','fixed'].includes(a.input.mode))point.mode=a.input.mode
   localStorage.setItem(key,JSON.stringify(point))
   if(area.isConnected)$('#restored35').textContent='已导入工况。请在计算页重新核对数据来源、栅压和测试条件。'
  }catch(e){toast(e.message)}
 }
 try{
  const [a,h]=await Promise.all([api('/curves/'+device.id),api('/history/'+device.id)])
  if(!area.isConnected||!$('#versions35')||d!==device)return
  updateRecognition(a)
  device.grades=a.grades
  $('#versions35').innerHTML=`<p>数据库 V${h.schema/10} · 参数版本 ${h.version} · ${h.migration.length} 条迁移记录 · ${h.changes.length} 条修订</p>`+h.changes.map(x=>`<p>${esc(x.at)} UTC　${esc(x.previous.k)}　修订前 ${esc(x.previous.vals.join(' / '))} ${esc(x.previous.u)}</p>`).join('')
  $('#q')?.oninput()
 }catch(e){if(area.isConnected){updateRecognition({manualOnly:true});toast(e.message)}}
}
const show35=(n,unit='')=>n==null?'未取得':fmt(n)+unit
function safety35(info,limits){
 const f=(id,label,v)=>field3(id+'35',label,v)
 $('#guard35').innerHTML=`<h3>工程约束</h3><p>额定 VDSS　${show35(limits.v,' V')}　·　栅压 ${show35(limits.gMin)} 至 ${show35(limits.gMax,' V')}　·　Tj 上限 ${show35(limits.tjMax,' °C')}　·　IDM ${show35(limits.pulse,' A')}</p>
 <div class="fields">${f('spike','附加尖峰 / V',0)}${f('derate','最大耐压利用率 / %',100)}${f('gateOn','开通 VGS / V','')}${f('gateOff','关断 VGS / V','')}${f('tj','预估结温 / °C','')}</div>
 <small>默认尖峰为零、未降额，仅用于探索。留空项不校验。IDM 仅按理想均流检查，不代表通过 SOA。</small>
 <details><summary>可选 · SOA 手动包络</summary><p>按当前壳温和脉冲条件在原图内选择一个保守矩形，三项同时填写。以含尖峰电压、单管峰值电流和有效死区作筛查，不能代替实际应力轨迹。</p><div class="fields">${f('soaV','电压上限 / V','')}${f('soaI','电流上限 / A','')}${f('soaT','脉宽上限 / ns','')}</div></details>
 <details id="mc35"><summary>容差分析 · Monte Carlo</summary><label><input id="enable35" type="checkbox"> 运行随机抽样</label>
 <div class="fields">${f('count','样本数 8–1000',128)}${f('seed','随机种子',35)}${f('bus','母线 ±%',5)}${f('current','初始电流 ±%',10)}${f('L','电感 ±%',10)}${f('dead','死区 ±%',10)}${f('C','Coss 整体 ±%',20)}</div>
 <small>各项独立均匀抽样，等效电压源不变。计入越界样本。探索比例不代表实际良率。</small></details>`
}
function options35(o,info){
 o.stamp=info.stamp;o.ack=!!$('#ack35')?.checked;o.joint=!!$('#joint35')?.checked
 for(const k of ['spike','derate','gateOn','gateOff','tj','soaV','soaI','soaT'])o[k]=val3(k+'35')===''?null:num3(k+'35')
 if($('#enable35').checked)o.mc=Object.fromEntries(['count','seed','bus','current','L','dead','C'].map(k=>[k,num3(k+'35')]))
}
async function fit35(device,index){
 const host=$('#fit35');host.replaceChildren();const area=document.createElement('div');host.appendChild(area)
 area.textContent='检查 Coss、Qoss 与 Eoss 的重叠区间…'
 try{
 const f=await api('/fit/'+device.id+'/'+index)
 if(!area.isConnected)return
 if(!f.available){area.textContent='没有可配对的原图，保留原始 Coss。'+f.excluded.join(' · ');return}
 const models=f.candidates.map(c=>`<tr><td>${c.model}</td><td>${fmt(c.before)}%</td><td>${fmt(c.after)}%</td></tr>`).join('')
 const err=(x,z)=>fmt(Math.abs(x/z-1)*100)+'%'
 area.innerHTML=`<details><summary>联合拟合 · Coss + ${f.refs.join(' + ')} · ${f.model}</summary>
 <p>在重叠区前 65% 拟合，余下区间选择模型。倍率约束 ±15%。原始值保持不变。</p>
 <table><tr><th>模型</th><th>留段偏差 · 原图</th><th>留段偏差 · 拟合</th></tr>${models}</table>
 <p>${f.excluded.map(esc).join(' · ')}</p>
 ${f.tests.length?f.tests.map(t=>`<p>独立表格 · P.${t.p}　${t.k} @ ${fmt(t.v)} V　偏差 ${err(t.before,t.ref)} → ${err(t.after,t.ref)} ${Math.abs(t.after-t.ref)>Math.abs(t.before-t.ref)?'<b class="bad">偏差增大</b>':''}</p>`).join(''):'无独立表格对照，留段结果只用于模型选择。'}
 ${f.used?'<label><input id="joint35" type="checkbox"> 本次使用 D 级拟合曲线 · 上方低压图仍展示原图补段</label>':''}</details>`
 }catch(e){area.textContent=e.message}
}
function analysis35(box,r,o){
 const m=r.mc
 box.insertAdjacentHTML('afterbegin',`<div class="issue34">${o.joint?'D 级拟合试算':'原图试算'}　·　含尖峰耐压余量 ${fmt(r.guard.margin)} V　·　单管峰值 ${fmt(r.guard.peak)} A<br>${r.guard.unknown.join('　·　')}</div>`)
 if(!m)return
 box.insertAdjacentHTML('beforeend',`<div class="dist35"><h3>随机抽样 ${m.count} 次 · 到轨并保持 ${fmt(m.held*100)}%</h3>
 ${Object.entries(m.counts).map(([name,n])=>`<div><span>${esc(name)}</span><meter min="0" max="${m.count}" value="${n}"></meter><b>${n}</b></div>`).join('')}
 <p>到轨时间 P5 / P50 / P95　${m.times.length?m.times.map(fmt).join(' / ')+' ns':'—'}　·　仅统计可到轨且未越限样本</p></div>`)
}

