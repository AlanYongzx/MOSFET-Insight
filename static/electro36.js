'use strict'
function apply38(o,s){
 o.stamp=s.stamp
 if(s.boundary==='JA'){
  Object.assign(o,{ta:o.tc,ja:o.jc,board:val3('board38'),mount:$('#mount38').checked})
  delete o.tc;delete o.jc
 }
 return o
}
async function electro36(side=window.side38||'JC'){
 window.side38=null
 const ja=side==='JA'
 const area=$('#view'),device=d,url='/thermal/'+device.id+'?boundary='+side
 area.innerHTML='<section class="panel lab">正在提取单脉冲热阻抗…</section>'
 let s
 try{s=await api(url)}catch(e){failure310(area,e.message);return}
 if(!area.isConnected||device!==d||tab!==10)return
 const z=s.curve,h=s.fit,p=s.params,F=pretty3
 const field=(k,label,v)=>field3('et_'+k,label,p[k]?.value??v??'')
 const rcTable=(a,normalized=false)=>`<table><thead><tr><th>支路</th><th>${normalized?'R / Rθ':'R · K/W'}</th><th>τ · s</th><th>C · J/K</th></tr></thead><tbody>${a.map(([r,t],i)=>`<tr><td>${i+1}</td><td>${F(r)}</td><td>${F(t)}</td><td>${normalized?'待换算':F(t/r)}</td></tr>`).join('')}</tbody></table>`
 function chart(){
  if(!z)return '<p class="issue34 attention34">未识别到可靠的结到壳单脉冲支路。可输入手册 Foster 系数，或按稳态 RθJC 计算。</p>'
  const [l,t,r,b]=z.box,[w,height]=z.size
  const lines=[{color:'#087e76',points:z.data.map(([x,y])=>[Math.log10(x),Math.log10(y)])}]
  if(h)lines.push({color:'#e98b39',points:z.data.map(([x],i)=>[Math.log10(x),Math.log10(h.prediction[i])])})
  return `<p>第 ${z.page} 页 · ${esc(z.method)} · ${z.normalized?'归一化 ZθJC / RθJC':'绝对 ZθJC (K/W)'} · ${z.data.length} 点</p>
  <div class="plots34"><div><svg viewBox="${l-42} ${t-15} ${r-l+64} ${b-t+40}"><image href="/doc/${device.id}/${z.page}" width="${w}" height="${height}"/><polyline fill="none" stroke="#dc007c" stroke-width="1.3" points="${z.xy.join(' ')}"/></svg><p>粉色为单脉冲候选 · <a target="_blank" href="/doc/${device.id}/${z.page}">查看原页</a></p></div>
  <div>${graph34(lines,'log₁₀(t / s)',z.normalized?'log₁₀(Z / Rθ)':'log₁₀(Z / K·W⁻¹)')}<p>青色为提取值 · 橙色为拟合值</p></div></div>
  <p>横轴 ${z.axes[0]} – ${z.axes[1]} s　纵轴 ${z.axes[2]} – ${z.axes[3]}　${h?`留出 ${h.hold} 点相对 RMS ${F(h.rms)}% · 全点最大偏差 ${F(h.worst)}%`:'拟合失败'}</p>
  ${h?`<details><summary>${h.rc.length} 阶 Foster · 同图留出误差仅反映拟合质量</summary>${rcTable(h.rc,z.normalized)}</details>`:''}${h&&(h.rms>10||h.worst>25)?'<p class="issue34 attention34">残差超限，已禁用自动网络。请核对原图或输入手工网络。</p>':""}<button id="points36">↓ Zth CSV</button>`
 }
 const html=`<section class="panel lab nl34"><div class="between"><h2>瞬态热阻抗 · ZθJC</h2><small>V3.10　单管 / 固定壳温</small></div>${chart()}
 <p>${s.ref?'热阻原文 P.'+s.ref.p+' · '+esc(s.ref.text):'未补充识别单独的 RθJC 文本'}</p>
 <div class="fields">${options3('net36','热模型',[...(h&&h.rms<=10&&h.worst<=25?[['auto','原图拟合 · 待确认']]:[]),['dc','连续稳态 · RθJC'],['manual','手工 Foster 网络']])}${field('jc','RθJC / K/W')}${field('tc','壳温 / °C',ja?'':60)}${field('limit','结温上限 / °C',125)}</div>
 <div id="confirmBox36" class="issue34 attention34"><label><input id="confirm36" type="checkbox"> 已核对单脉冲支路、坐标端点、结到壳边界与封装，启用候选试算</label></div>
 <label id="manual36">每行填 R (K/W), τ (s)，直接替代热阻输入<br><textarea rows="4" id="rc36" placeholder="0.2, 0.001"></textarea></label>
 <div class="fields">${field('period','包络周期 / ms',10)}${field('duty','负载占空比 0–1',h&&h.rms<=10&&h.worst<=25 ? .5 : 1)}</div>
 <p>负载内每周期一次开关，间歇段功耗为零。连续稳态占空比填 1。绝对曲线使用拟合总热阻，归一化曲线乘 RθJC。</p></section>
 <section class="panel lab nl34"><h2>损耗预算 · 有效负载段</h2>
 <p class="issue34 attention34">电压与电流使用幅值。预填值取自表格首个可用条件，工况和温度系数为示例。请按实际栅压、电流和温度修正。空白缺失项不会自动补成典型值。${p.limit?'':'125 °C 为示例上限。'}</p>
 <details><summary>核对参数来源、测试条件与限值</summary>${Object.entries(p).map(([k,a])=>`<p>${esc(k)} · P.${a.p}　${esc(a.text)}</p>`).join('')}</details>
 <div class="fields">${field('v','母线幅值 / V',Math.min(100,(Math.abs(p.rated?.value)||24)*.5))}${field('f','开关频率 / kHz',100)}${field('irms','沟道全周期 RMS / A',3)}${field('r','RDS(on) 25°C / mΩ')}
 ${options3('loss36','开关损耗',[['split','分项估算'],['energy','总 Eon + Eoff']])}</div>
 <div id="split36"><p>按硬开关三角形交叠估算。仅填归属于本管且未计入其他项的恢复比例和电容耗散。</p><div class="fields">${field('ion','开通电流 / A',5)}${field('ioff','关断电流 / A',5)}${field('tr','开通交叠 / ns')}${field('tf','关断交叠 / ns')}${field('rr','Qrr / nC')}${field('rrShare','V·Qrr 分摊 0–1',1)}${field3('et_oss','电容实际耗散 / μJ','')}</div></div>
 <div id="energy36"><p>输入含恢复及输出电容的总能量，分项估算自动停用。</p><div class="fields">${field('eon','Eon / μJ')}${field('eoff','Eoff / μJ')}</div></div>
 <div class="fields">${field('q','Qg / nC')}${field('swing','栅极摆幅 / V',10)}${field('share','片内栅损比例 0–1',0)}${field('dead','每周期二极管导通 / ns',100)}${field('id','二极管电流 / A',5)}${field('vf','VSD / V')}${field('leak','漏电 / μA')}${field('block','阻断占比 0–1',.5)}${field('extra','附加耗散 / μJ 每周期',0)}</div>
 <details><summary>电热反馈 · 以 25 °C 为基准的线性相对温度系数</summary><div class="fields">${field('alpha','导通 / K⁻¹',.005)}${field('beta','开关合计 / K⁻¹',0)}${field('gamma','二极管 / K⁻¹',0)}</div></details>
 <button class="primary3" id="solve36">计算损耗与结温</button> <button id="export36" disabled>↓ 结果 CSV</button><div id="result36" aria-live="polite"></div></section>`
 const status=!z?'未检出':!h||h.rms>10||h.worst>25?'拟合未通过':'待核图'
 area.innerHTML=`<section class="panel lab nl34"><div class="between"><h2>识别诊断 · ${side} · ${status}</h2><button id="edit38">标定 / 重试</button></div>
 <div class="tools3">${options3('boundary38','热边界',[['JC','JC · 结到壳'],['JA','JA · 结到环境']])}<span>自动候选　${s.available.join(' / ')||'无'}　${s.corrected?'正在使用人工标定':''}</span>${s.corrected?'<button id="restore38">恢复自动结果</button>':''}</div>
 ${ja?'<p class="issue34 attention34">仅适用于所填 PCB 安装条件。请按同一组铜面积、铜厚和气流条件输入 RθJA 与环境温度，切换边界会重置表单。</p>'+field3('board38','安装条件与 RθJA 来源','','text')+'<label><input id="mount38" type="checkbox"> 已核对板级条件及热边界</label>':''}
 <p>${esc(s.diagnosis.join(' · ')||'已匹配原图模板')}。请复核时间范围、归一化与分支，必要时重新标定。${z?.support?'路径像素支持 '+Math.round(z.support*100)+'%（不代表准确率）':''}</p></section>`+(ja?html.replaceAll('θJC','θJA').replaceAll('结到壳','结到环境').replaceAll('壳温','环境温度'):html)
 $('#boundary38').value=side
 $('#boundary38').onchange=()=>{window.side38=val3('boundary38');render()}
 $('#edit38').onclick=()=>{
  const page=z?.page||Number(s.diagnosis.join(' ').match(/P\.(\d+)/)?.[1])||1
  const [l,t,r,b]=z?.box||[],[w,H]=z?.size||[]
  window.pending31={p:page,xy:z?[[l/w,b/H],[r/w,t/H]]:[],kind:'Z'+side+'|'+(z&&!z.normalized?'K/W':'×'),axes:z?.axes||['','','',''],logs:z?.logs??'xy',note:'单脉冲'}
  tab=7;render()
 }
 if(s.corrected)$('#restore38').onclick=async()=>{if(confirm('移除该边界人工标定？')){await api('/studio/'+device.id,{restore:side});window.side38=side;render()}}
 if(z)$('#points36').onclick=()=>download3(device.name+'-Zth'+side,[['s',z.normalized?'Z/R':'K/W','fit','page','x_pt','y_pt'],...z.data.map((a,i)=>[...a,h?.prediction[i],z.page,...z.xy[i]])])
 pulse37(area,s,device,url)
 const result=$('#result36'),save=$('#export36')
 let turn=0
 function update(){
  turn++;result.innerHTML='';save.disabled=true
  $('#manual36').hidden=val3('net36')!='manual';$('#confirmBox36').hidden=val3('net36')!='auto'
  $('#split36').hidden=val3('loss36')!='split';$('#energy36').hidden=!$('#split36').hidden
 }
 area.oninput=update;update()
 $('#solve36').onclick=async()=>{
  const id=++turn,o={version:s.version,network:val3('net36'),loss:val3('loss36'),confirm:$('#confirm36').checked}
  for(const a of area.querySelectorAll('input[id^=et_]'))o[a.id.slice(3)]=a.value===''?null:a.valueAsNumber
  if(o.network==='manual')o.rc=val3('rc36').trim().split(/\n/).map(row=>row.trim().split(/[,，\s]+/).map(Number))
  save.disabled=true
  try{
   const a=await api(url,apply38(o,s))
   if(!result.isConnected||turn!==id)return
   const cards=[['周期平均管耗',a.mean,' W'],['最低 Tj',a.minimum,' °C'],['峰值 Tj',a.peak,' °C'],['结温裕量',a.limit-a.peak,' K']]
   const parts=Object.entries(a.parts)
   result.innerHTML=`<div class="cards34">${cards.map(([k,v,u])=>`<div>${k}<strong>${F(v)}${u}</strong></div>`).join('')}</div>
   ${a.warnings.map(x=>`<p class="issue34 attention34">${esc(x)}</p>`).join('')}
   <p>迭代 ${a.iterations} 次 · 反馈增益 ${F(a.gain)} · 负载段平均 ${F(a.active)} °C · 周期平均 ${F(a.average)} °C</p>
   <div class="plots34"><div>${parts.map(([k,w])=>`<div class="between"><span>${k}</span><b>${F(w)} W</b></div>`).join('')}<hr>段内管耗 ${F(a.power)} W · 外部驱动 ${F(a.driver)} W</div>
   <div>${a.trace.length?graph34([1,2].map((j,i)=>({color:['#087e76','#e98b39'][i],points:a.trace.map(row=>[row[0],row[j]])})),'时间 / ms','Tj / °C',null,true)+'青色为周期稳态，橙色为同功率冷启动首脉冲':'连续稳态，未生成瞬态波形'}</div></div>
   ${a.rc.length?rcTable(a.rc):''}<p>固定${ja?'环境温度':'壳温'}与负载段等效恒功率，未解析单次开关温升、散热器动态或 SOA。请结合实测复核。</p>`
   save.disabled=false
   save.onclick=()=>download3(device.name+'-electro-'+side,[['device',device.name],...Object.entries(o).map(([k,v])=>[k,JSON.stringify(v)]),...cards,...parts,['driver_W',a.driver],...a.warnings.map(w=>['warning',w]),['K/W','tau_s'],...a.rc,['ms','periodic_C','cold_C'],...a.trace])
  }catch(e){if(id===turn)result.innerHTML=`<p class="issue34 attention34">${esc(e.message)}</p>`}
 }
}

