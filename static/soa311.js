'use strict'
async function soaView311(){
 const area=$('#view'),doc=d,url='/soa311/'+doc.id
 const fmt=v=>v==null?'—':Number(v.toPrecision(4)).toString()
 const time=t=>t==null?'待配对':t===0?'DC':t>=1000?fmt(t/1000)+' ms':fmt(t)+' µs'
 const colors=['#006960','#dc5611','#7151bf','#1764a1','#b12851','#6a7610','#854523']
 area.innerHTML='<div class="panel pad">正在定位 SOA 图框与脉宽标注…</div>'
 let data
 try{data=await api(url)}catch(e){area.textContent=e.message;return}
 if(!area.isConnected)return
 const fs=data.frames,th=data.thermal,rs=data.ratings.IDM
 const fields=(id,name,v)=>field3(id+'311',name,v??'')
 const options=(id,title,items)=>options3(id+'311',title,items)
 const pick=()=>fs[+val3('frame311')]
 const rank=fs.findIndex(f=>f.branches.some(q=>q.us))
 const idx=rank>=0?rank:Math.max(0,fs.findIndex(f=>f.branches.length))
 area.innerHTML=`<div id="soa311"><div class="panel pad">
 <div class="between"><div><small>V3.12　/　矩形电应力 · 固定壳温</small><h2>安全工作区与过流能力</h2></div><div class="tools3"><button data-tab="7">手动标定</button><button data-tab="10">核对 Zth</button></div></div>
 <div class="notice">使用脉冲期间同时出现的 |VDS| 和 |ID|。工作区边界、封装及温度需逐项核对。结果仅供筛查，不用于确定短路耐受时间或保护阈值。</div>
 <div class="sgrid"><div>
 ${options('frame','原图 / 热边界',fs.map((f,i)=>[i,'P.'+f.page+' · 图 '+(i+1)+' · '+f.boundary+' · '+f.title]))}
 <div id="graph311"></div>
 <div id="legend311"></div>
 <div class="tools3"><button id="open311">查看原页</button><button id="csv311">边界 CSV</button><label><input id="overlay311" type="checkbox" checked> 显示轨迹</label></div>
 <div id="desc311"></div>
 <details><summary>标定方法与计算边界</summary><p>自动候选依终点电流排序并与时长配对。部分图只能读到下降段，未覆盖的电压不外推。自动模式优先同脉宽，缺失时选下一条更长脉宽，最后才使用已识别的 DC 线。若标签不符，可指定单条分支并按原图填写脉宽。</p><p>手动补图请进入曲线标定，选自定义曲线，名称以 SOA 开头，X 单位 V，Y 单位 A，双对数坐标。单独保存每条边界后返回此页。</p><p>热模型按 P = |VDS| × |ID| 计算，关断期间功耗为零。按 Foster 网络各支路求解稳态周期峰值。重复应力、热点、动态雪崩及封装限流需另行验证。降额系数仅作用于 SOA 电流。</p></details>
 </div><div>
 <div id="status311"></div>
 <div class="inputs311">${options('branch','脉宽配对',[])}${fields('assigned','指定脉宽 µs · DC 填 0',null)}
 ${fields('v','脉冲 |VDS| / V',Math.min(100,Math.abs(data.vdss||100)*.5))}${fields('target','目标 |ID| / A',10)}
 ${fields('us','脉宽 / µs',100)}${fields('duty','占空比 % · 单次填 0',0)}
 ${fields('tc','固定壳温 / °C',25)}${fields('tj','结温上限 / °C',data.tj)}
 ${fields('derate','SOA 电流保留率 / %',100)}${fields('jc','归一化用 RθJC / K/W',data.jc)}</div>
 ${options('idmIndex','脉冲额定值 · 按封装核对',[['','选择 IDM'],...rs.map((q,i)=>[i,q.value+' A · P.'+q.p+' · '+q.condition])])}
 <small id="source311"></small>
 <div class="inputs311">${fields('maxus','IDM 脉宽上限 / µs',null)}${fields('maxd','IDM 占空比上限 / %',null)}</div>
 <p id="therm311">${th?'ZthJC · P.'+th.p+' · '+time(th.lo)+' 至 '+time(th.hi)+' · 拟合 RMS '+fmt(th.rms)+'%':'缺少合格 ZthJC 网络，可在电热仿真中核对或补标。'}${data.tempSource?'<br>结温候选 P.'+data.tempSource.p+' · '+esc(data.tempSource.text):''}</p>
 <label class="sconfirm"><input type="checkbox" id="confirmed311"> 已核对原图刻度、脉宽、封装、IDM 条件、壳温降额及 ZthJC，所选工况适用</label>
 <button class="primary3" id="solve311">分析过流限制</button></div></div></div>
 <div id="answer311" aria-live="polite"></div></div>`
 let generation=0
 const graph=$('#graph311'),out=$('#answer311')
 function reset(clear=true){
  generation++;out.innerHTML='';if(clear)$('#confirmed311').checked=false
  $('#solve311').disabled=!pick()?.branches.length
 }
 function draw(row){
  const f=pick()
  if(!f){graph.innerHTML='<p>未定位到 SOA 图，请按下方方法手动标定。</p>';return}
  const [l,t,r,b]=f.box,[w,h]=f.size
  const [a,z,m,n]=f.axes||[1,10,1,10]
  const x=v=>l+(r-l)*relative(v,a,z,true),y=v=>b-(b-t)*relative(v,m,n,true)
  const target=num3('target311'),v=num3('v311'),single=val3('branch311')
  let paths=f.branches.map((q,i)=>`<polyline fill="none" stroke="${colors[i%colors.length]}" stroke-width="1.25" opacity="${single===''||+single===i?1:.15}" points="${q.points.map(([u,j])=>x(u)+','+y(j)).join(' ')}"/>`).join('')
  if(v>=a&&v<=z&&f.axes){
   paths+=`<path stroke="#132e45" stroke-width=".6" stroke-dasharray="2 2" d="M${x(v)},${t}V${b}"/>`
   if(target>=m&&target<=n)paths+=`<circle cx="${x(v)}" cy="${y(target)}" r="2.6" fill="#db174f" stroke="white" stroke-width=".6"/>`
  }
  graph.innerHTML=`<svg viewBox="${l-34} ${t-16} ${r-l+69} ${b-t+46}"><image href="/doc/${doc.id}/${f.page}" width="${w}" height="${h}"/><g>${$('#overlay311').checked?paths:''}</g></svg>`
 }
 function branchChanged(){
  const q=pick()?.branches[val3('branch311')]
  $('#assigned311').disabled=!q;$('#assigned311').value=q?.us??''
  reset();draw()
 }
 function frameChanged(){
  const f=pick()
  $('#open311').disabled=!f;$('#csv311').disabled=!f?.branches.length
  const menu=$('#branch311')
  menu.replaceChildren(new Option('自动 · 按时长选择',''))
  if(!f){reset();draw();return}
  f.branches.forEach((q,i)=>menu.add(new Option('分支 '+(i+1)+' · '+time(q.us),i)))
  if(!f.branches.some(q=>q.us!=null)&&f.branches.length)menu.value='0'
  $('#legend311').innerHTML=f.branches.map((q,i)=>`<button data-curve="${i}" style="color:${colors[i%colors.length]}">● ${i+1} · ${time(q.us)}</button>`).join('')
  $('#desc311').innerHTML='<p>'+esc(f.method)+' · '+(f.axes?'X '+fmt(f.axes[0])+'–'+fmt(f.axes[1])+' V，Y '+fmt(f.axes[2])+'–'+fmt(f.axes[3])+' A':'轴刻度不足')+' · '+f.branches.length+' 条轨迹</p><p>'+esc(f.issues.join(' · ')||'脉宽为候选值，请核对原图')+'</p><details><summary>文字与脉宽证据</summary><p>'+esc(f.context)+'</p></details>'
  $('#status311').textContent=f.branches.length?'红点为目标工况 · 只在提取区间内插值':'本图需手动标定'
  branchChanged()
 }
 function ratingChanged(){
  const q=rs[val3('idmIndex311')]
  $('#source311').textContent=q?.text||'缺少原始额定值或需选择封装'
  $('#maxus311').value=q?.maxus??'';$('#maxd311').value=q?.maxd??''
  reset()
 }
 $('#frame311').value=String(idx)
 $('#frame311').onchange=frameChanged;$('#branch311').onchange=branchChanged
 $('#legend311').onclick=e=>{if(e.target.dataset.curve!=null){$('#branch311').value=e.target.dataset.curve;branchChanged()}}
 $('#idmIndex311').onchange=ratingChanged
 if(rs.length&&!rs[0].multi)$('#idmIndex311').value='0'
 $('#jc311').disabled=!th?.norm
 $('#open311').onclick=()=>{page=pick().page;tab=2;render()}
 $('#csv311').onclick=()=>download3(doc.name+'-SOA-P'+pick().page,[['branch','candidate_us_0_DC','VDS_V','ID_A','page'],...pick().branches.flatMap((q,i)=>q.points.map(pt=>[i+1,q.us,...pt,pick().page]))])
 $('#soa311').oninput=e=>{if(e.target.id!=='overlay311')reset(e.target.id!=='confirmed311');draw()}
 frameChanged();ratingChanged()
 $('#solve311').onclick=async()=>{
  const token=++generation
  const cfg={confirmed:$('#confirmed311').checked,signature:data.signature}
  for(const key of ['frame','branch','assigned','v','target','us','duty','tc','tj','jc','derate','idmIndex','maxus','maxd']){
   const s=val3(key+'311');cfg[key]=s===''?null:+s
  }
  out.innerHTML='<div class="panel pad">正在求解…</div>'
  try{
   const {rows}=await api(url,cfg)
   if(!area.isConnected||token!==generation)return
   const q=rows[0],cause=q.errors.join(' · '),keys=['IDM','SOA','ZthJC']
   const head=['脉宽','占空比','采用边界','IDM / A','SOA / A','热限制 / A','筛查上限 / A','目标峰值 Tj / °C','限制或缺项']
   const record=a=>[time(a.us),fmt(a.duty)+'%',time(a.pick),...keys.map(k=>fmt(a.bounds[k])),fmt(a.imax),fmt(a.peak),a.lead||a.errors.join(' · ')]
   out.innerHTML=`<div class="panel pad"><div class="between"><h2>${q.imax?'工况筛查上限　'+fmt(q.imax)+' A · '+q.lead:'无法合并上限'}</h2><button id="export311">工况 CSV</button></div>
   <div class="caps311">${keys.map(k=>'<div>'+k+'<strong>'+fmt(q.bounds[k])+' A</strong></div>').join('')}<div>相对目标余量<strong>${fmt(q.margin)} A</strong></div></div>
   <p class="bad">${esc(cause)} ${q.margin<0?'目标电流超过筛查上限':''} ${q.peak!=null&&q.peak>=cfg.tj?'目标结温触及或超过上限':''}</p>
   <p>有效 ZthJC　${fmt(q.z)} K/W　·　${q.freq?fmt(q.freq)+' Hz':'单脉冲'}　·　目标脉冲起始 / 峰值结温　${fmt(q.initial)} / ${fmt(q.peak)} °C</p>
   <p>${esc(q.notes.join(' · '))}</p><div class="scroll"><table><thead><tr>${head.map(k=>'<th>'+k+'</th>').join('')}</tr></thead><tbody>${rows.map(a=>'<tr>'+record(a).map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')}</tbody></table></div>
   <p>首行为输入工况。其余行沿用同一电压、壳温与降额。温度仅为目标电流下的平均结温模型估算，不覆盖局部热点。单脉冲 SOA 不能证明重复脉冲可靠性。</p></div>`
   $('#export311').onclick=()=>download3(doc.name+'-SOA-sweep',[['VDS_V','target_A','TC_C','Tj_limit_C','SOA_percent','page',...head,'说明'],...rows.map(a=>[cfg.v,cfg.target,cfg.tc,cfg.tj,cfg.derate,pick().page,...record(a),a.notes.join(' / ')])])
   out.scrollIntoView({block:'nearest'})
  }catch(e){if(token===generation)out.textContent=e.message}
 }
}
