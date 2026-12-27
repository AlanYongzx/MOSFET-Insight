'use strict'
// Work in the PDF coordinate system. View transforms never change measurements.
const chartDrafts312=new WeakMap()
async function charts312(){
 const holder=document.createElement('div'),device=d,url='/charts312/'+device.id,jump=window.jump312
 window.jump312=null
 holder.className='cw312'
 $('#view').replaceChildren(holder)
 const get=s=>holder.querySelector(s),all=s=>[...holder.querySelectorAll(s)]
 holder.innerHTML='<div class="panel" role="status">正在定位图框、标定坐标并提取轨迹，首次分析可能需要一些时间…</div>'
 let data
 try{data=await api(url)}catch(e){
  if(!holder.isConnected)return
  holder.innerHTML='<div class="panel">'+esc(e.message)+' <button>重新载入</button> <button data-tab="7">传统手动标定</button></div>'
  get('button').onclick=charts312;return
 }
 if(!holder.isConnected)return
 if(!device.items.length)data.errors.unshift('未提取到器件参数，请确认是数据手册而非模型或参考设计，并人工核对图表。')
 const entries=data.panels,types={output:'输出特性',transfer:'转移特性',capacitance:'电容特性',energy_v:'开关能量 / 电压',energy_i:'开关能量 / 电流',rds:'导通电阻',qoss:'输出电荷',eoss:'输出能量',other:'其他图表'}
 const color=i=>['#007f70','#be3070','#125de4','#bf5600','#713ae4','#0a92b1','#98380a','#6a8304'][i%8]
 const btn=(action,text,cls='')=>`<button type="button" class="${cls}" data-act="${action}">${text}</button>`
 const fmt=v=>Number.isFinite(v)?String(+v.toPrecision(6)):'—',num=v=>v.trim()&&isFinite(+v)?+v:null
 const clamp=(v,a,b)=>Math.max(a,Math.min(v,b))
 const memo=chartDrafts312.get(device)
 const drafts=memo?.revision===data.revision?memo.panels:new Map()
 chartDrafts312.set(device,{revision:data.revision,panels:drafts})
 for(const q of drafts.values())if(!entries.some(t=>t.id===q.id))entries.push(structuredClone(q))
 let panel,idx=0,line=0,mode='pan',selected=-1,history=[],drag=null,img,focus,zoom=1,busy=false
 const kinds=Object.entries(types).map(([v,n])=>`<option value="${v}">${n}</option>`).join('')
 const modes={pan:'查看',frame:'调图框',tickX:'＋ X 基准',tickY:'＋ Y 基准',point:'修正点',add:'补描点'}
 const tips={pan:'拖动平移 · 滚轮缩放 · 点彩线选中',frame:'右图拖动角点微调，或从空白处拖出新框',tickX:'右图点击竖向网格线并填写 X 值，拖动圆点微调',tickY:'右图点击横向网格线并填写 Y 值，拖动圆点微调',point:'在右图拖动选中曲线上的点，松开固定 · 方向键微调，Shift 更细',add:'在右图点选曲线，按横坐标自动排序'}
 const axis=(a,i)=>`<div class="axis"><b>${a.toUpperCase()}</b>${['最小值','最大值'].map((t,j)=>`<label>${t}<input type="number" step="any" data-limit="${i+j}" placeholder="待填"></label>`).join('')}<label>单位<input data-field="${a}unit" maxlength="24"></label><label>类型<select data-scale="${a}"><option value="">线性</option><option value="${a}">对数</option></select></label></div>`
 holder.innerHTML=`<section class="panel">
 <div class="ct"><h2>图表工作台</h2><span class="quiet" id="cCount"></span><span class="grow"></span><span class="state" id="cState"></span>${btn('undo','撤销')}${btn('reset','还原')}${btn('save','保存整图','primary')}<a id="cCSV" hidden download>↓ CSV</a></div>
 <div class="ct">${btn('prev','上一张')}<select id="cList" class="grow" aria-label="图表目录"></select>${btn('next','下一张')}<label>页<input type="number" id="cPage" min="1" max="${data.sizes.length}">/ ${data.sizes.length}</label>${btn('new','＋ 手动框图')}</div>
 <div class="ct quiet"><span id="cSource"></span><span id="cTitle" class="grow"></span></div>
 <div class="warn" id="cIssues"></div>
 <div class="ct edithead">${Object.entries(modes).map(([a,t])=>btn(a,t)).join('')}<span class="grow"></span>${btn('out','−')}${btn('in','＋')}${btn('fit','单图')}${btn('page','整页')}</div>
 <div class="panes"><div class="pane original"><div class="caption">原图</div><canvas aria-label="数据手册原图"></canvas></div><div class="pane overlay"><div class="caption">叠加预览 · 在此编辑</div><canvas aria-label="图框与曲线叠加" tabindex="0"></canvas></div></div>
 <div class="status"><span id="cTip"></span><span id="cRead"></span></div>
 <div class="legend"></div>
 <div class="ct checks312"><label><input id="cPair" type="checkbox" checked>并排</label><label><input id="cRefs" type="checkbox">基准线</label><label><input id="cLines" type="checkbox" checked>曲线</label><label><input id="cSolo" type="checkbox">仅选中线</label><span class="grow"></span>${btn('calibrate','按框读刻度')}${btn('trace','按框重新分线')}</div>
 </section>
 <div class="controls"><section class="panel"><div class="ct"><h3>坐标校准</h3><span class="grow"></span><select data-field="kind" aria-label="图表类型">${kinds}</select></div>
 ${axis('x',0)}${axis('y',2)}
 <div class="lineEditor"><label>图题<input maxlength="320" data-field="title"></label><label>整图工况<input maxlength="320" data-field="condition" placeholder="如 TJ = 25 °C"></label></div>
 <div class="ct edithead"><h3>刻度基准</h3><span class="grow"></span>${btn('snap','对齐原图网格')}${btn('applyX','拟合 X')}${btn('applyY','拟合 Y')}</div>
 <small>按所选轴类型拟合，至少需要两个基准。使用三点以上可核对残差。橙色数值与当前量程相差超过轴长 2%。</small>
 <div class="ticklist"></div></section>
 <section class="panel"><div class="ct"><h3>轨迹与工况</h3><span class="grow"></span>${btn('plus','＋ 新建曲线')}${btn('remove','删除选中线')}</div>
 <div class="traceinfo"></div><div class="extent"></div><div class="lineEditor"><label>名称<input maxlength="320" data-line="label" list="cNames"></label><datalist id="cNames"><option>Ciss</option><option>Coss</option><option>Crss</option><option>Qoss</option><option>Eoss</option><option>Eon</option><option>Eoff</option><option>Etot</option><option>RDS(on)</option></datalist><label>工况<input data-line="condition" maxlength="320"></label></div>
 <div class="ct edithead">${btn('handoff','送到曲线标定 ↗')}<span class="quiet" id="cSelected"></span>${btn('drop','删除点')}</div><div class="warn" id="cLineIssues"></div>
 <p class="quiet">可在原图叠加层逐点修正。若识别缺失，请先框出坐标边界、核对两轴，再重新分线或新建曲线补描。</p>
 <p class="quiet">草稿在当前器件会话内暂存，刷新前请保存。整图保存后可导出 CSV。支持的单线可送到曲线标定页，复核并另存后使用。</p></section></div>`
 const canvas=get('.overlay canvas'),canvases=all('canvas'),act=k=>get('[data-act="'+k+'"]')
 const dims=()=>data.sizes[panel.p-1]
 function catalog(){
  get('#cCount').textContent=entries.length+' 张 · '+entries.filter(q=>q.saved).length+' 已保存'
  get('#cList').innerHTML=entries.map((q,i)=>{
   const a=drafts.get(q.id)||q
   return `<option value="${i}">${esc([a.saved&&!drafts.has(q.id)?'✓':drafts.has(q.id)?'•':'','P.'+a.p,a.fig?'图 '+a.fig:'',types[a.kind]||'其他',a.lines?.length+' 条',a.title].filter(Boolean).join('  '))}</option>`
  }).join('')
  get('#cList').value=idx
  act('prev').disabled=!idx;act('next').disabled=idx>=entries.length-1
 }
 function state(){
  const dirty=drafts.has(panel.id)
  get('#cState').textContent=dirty?'草稿 · 未保存':panel.saved?'已保存':'候选 · 请核对'
  get('#cState').classList.toggle('changed',dirty)
  act('undo').disabled=!history.length
  act('reset').textContent=panel.id.startsWith('manual-')?'删除手动图':'还原'
  get('#cCSV').hidden=dirty||!panel.saved
  get('#cCSV').href=url+'/'+encodeURIComponent(panel.id)+'.csv'
 }
 function remember(){
  history.push(structuredClone(panel))
  if(history.length>12)history.shift()
  drafts.set(panel.id,panel)
  state()
 }
 function manual(p){
  if(!Number.isInteger(p)||p<1||p>data.sizes.length)return toast('请输入有效的 PDF 页码')
  const [w,h]=data.sizes[p-1]
  const q={id:'manual-'+Date.now(),p,fig:'',title:'手动图 '+p,kind:'other',box:[.15*w,.2*h,.85*w,.8*h],axes:Array(4).fill(null),ticks:{x:[],y:[]},logs:'',source:'手动',xunit:'',yunit:'',condition:'',issues:[],lines:[]}
  drafts.set(q.id,q);open(entries.push(q)-1,true)
 }
 function open(i,full=false){
  idx=i;history=[];line=0;selected=-1;drag=null
  panel=drafts.get(entries[i].id)||structuredClone(entries[i])
  panel.ticks||={};panel.ticks.x||=[];panel.ticks.y||=[];panel.lines||=[]
  get('#cPage').value=panel.p
  img=new Image()
  img.onload=paint
  img.onerror=()=>toast('原图加载失败，请检查本地服务并重新选择图表')
  img.src='/page312/'+device.id+'/'+panel.p
  fit(full);setMode(full?'frame':'pan');refresh()
 }
 function fit(full=false){
  const [w,h]=dims(),[l,t,r,b]=panel.box
  focus=full?[w/2,h/2,w,h]:[(l+r)/2-5,(t+b)/2,(r-l)*1.13+51,(b-t)*1.13+49]
  zoom=1;paint()
 }
 function setMode(m){
  mode=m;drag=null
  for(const a in modes)act(a).classList.toggle('active',a===m)
  if(m.startsWith('tick'))get('#cRefs').checked=true
  if(['add','point'].includes(m))get('#cLines').checked=true
  get('#cTip').textContent=tips[m]
  get('#cRead').textContent=''
  canvas.classList.toggle('edit',m!=='pan')
  paint()
 }
 function refresh(){
  catalog();state()
  get('#cSource').textContent=panel.source||'候选'
  get('#cTitle').textContent=panel.title
  get('#cIssues').textContent=[...(data.errors||[]),...(panel.issues||[]),valid()?'':'请补全递增的轴范围，对数轴起点须为正。'].filter(Boolean).join(' · ')
  all('[data-limit]').forEach(n=>n.value=panel.axes[n.dataset.limit]??'')
  all('[data-scale]').forEach(n=>n.value=panel.logs.includes(n.dataset.scale)?n.dataset.scale:'')
  all('[data-field]').forEach(n=>n.value=panel[n.dataset.field]??'')
  line=clamp(line,0,Math.max(0,panel.lines.length-1))
  const s=panel.lines[line]
  get('.legend').innerHTML=panel.lines.map((s,i)=>`<button class="${i===line?'active':''}" data-pick="${i}" title="${esc(s.condition)}"><i style="background:${color(i)}"></i>${i+1} · ${esc(s.label||'待命名')}</button>`).join('')||'<span class="quiet">没有轨迹，可按框重新分线或手动补描。</span>'
  get('.traceinfo').textContent=s?[s.method,s.xy.length+' 点',Number.isFinite(s.confidence)?'算法评分 '+fmt(s.confidence):''].filter(Boolean).join(' · '):'请新建曲线'
  get('.extent').textContent=s?.xy.length&&valid()?'起点　'+read(s.xy[0])+'\n终点　'+read(s.xy.at(-1)):''
  get('#cLineIssues').textContent=(s?.issues||[]).join(' · ')
  act('handoff').disabled=!s||!valid()||s.xy.length<2
  act('remove').disabled=!s
  all('[data-line]').forEach(n=>{n.disabled=!s;n.value=s?.[n.dataset.line]||''})
  tickList();readPoint();paint()
 }
 function readPoint(){
  const pt=panel.lines[line]?.xy[selected]
  act('drop').disabled=!pt;get('#cSelected').textContent=pt?'点 '+(selected+1)+' · '+read(pt):'在修正点模式选择一个点'
 }
 function valid(){const [a,b,c,e]=panel.axes;return panel.axes.every(Number.isFinite)&&b>a&&e>c&&(!panel.logs.includes('x')||a>0)&&(!panel.logs.includes('y')||c>0)}
 function value(pos,k){
  const lo=panel.axes[2*k],hi=panel.axes[2*k+1],f=fraction(pos,k)
  return panel.logs.includes('xy'[k])?lo*(hi/lo)**f:lo+(hi-lo)*f
 }
 function fraction(pos,k){const [l,t,r,b]=panel.box;return k?(b-pos)/(b-t):(pos-l)/(r-l)}
 function read([x,y]){return valid()?`X ${fmt(value(x,0))} ${panel.xunit||''}　Y ${fmt(value(y,1))} ${panel.yunit||''}`:`${fmt(x)}, ${fmt(y)} pt`}
 function tickList(){
  get('.ticklist').innerHTML=['x','y'].map((a,k)=>panel.ticks[a].map(([pos,v],i)=>{
   const log=panel.logs.includes(a),lo=panel.axes[k*2],hi=panel.axes[k*2+1]
   const err=log?Math.log(v/lo)/Math.log(hi/lo):(v-lo)/(hi-lo)
   const bad=valid()&&(!isFinite(err)||Math.abs(err-fraction(pos,k))>.02)
   return `<div class="ct tickrow"><b class="${bad?'invalid':''}">${a.toUpperCase()}${i+1}</b><input type="number" step="any" data-tick="${a}${i}" value="${esc(v)}" aria-label="刻度值"><small class="grow ${bad?'invalid':''}">${fmt(pos)} pt ${bad?'· 偏离':''}</small><button data-deltick="${a}${i}">移除</button></div>`
  }).join('')).join('')||'<small>暂无基准。可按框读刻度，或在右图添加 X 和 Y 基准。</small>'
 }
 // Measure rule locations in the original bitmap, independent of screen zoom.
 function gridAlign(){
  if(!img.naturalWidth)return toast('请等待原页加载')
  const [W,H]=dims(),[l,t,r,b]=panel.box
  const w=Math.min(1400,Math.round((r-l)*img.naturalWidth/W)),h=Math.min(1400,Math.round((b-t)*img.naturalHeight/H))
  if(w<20||h<20)return toast('请先放大图框')
  const cv=document.createElement('canvas');cv.width=w;cv.height=h
  const ctx=cv.getContext('2d')
  ctx.drawImage(img,l*img.naturalWidth/W,t*img.naturalHeight/H,(r-l)*img.naturalWidth/W,(b-t)*img.naturalHeight/H,0,0,w,h)
  const pixels=ctx.getImageData(0,0,w,h).data
  let changed=0,matched=0,minor=0
  const updates=structuredClone(panel.ticks)
  for(const [a,k,n] of [['x',0,w],['y',1,h]]){
   const sum=new Float32Array(n)
   for(let j=0;j<h;j++)for(let i=0;i<w;i++){
    const u=4*(i+j*w)
    if(Math.max(pixels[u],pixels[u+1],pixels[u+2])<246)sum[k?h-1-j:i]+=1/(k?w:h)
   }
   const rules=[0,1]
   for(let j=1;j<n-1;j++){
    if(sum[j]<.56)continue
    let e=j;while(e<n-1&&sum[e+1]>=.56)e++
    if(e-j<n*.018)rules.push((j+e+1)/(2*n))
    j=e
   }
   const [lo,hi]=panel.axes.slice(k*2,k*2+2),lg=panel.logs.includes(a)
   const coord=v=>lg?Math.log(v/lo)/Math.log(hi/lo):(v-lo)/(hi-lo)
   if(lg&&valid()){
    for(let i=Math.floor(Math.log10(lo));i<Math.ceil(Math.log10(hi));i++)for(let z=2;z<10;z++){
     const x=coord(z*10**i);if(x>0&&x<1&&rules.some(r=>Math.abs(r-x)<.004))minor++
    }
   }
   const used=new Set()
   for(const tick of updates[a]){
    const f=fraction(tick[0],k),expected=valid()?coord(tick[1]):f
    if(!Number.isFinite(expected)||Math.abs(expected-f)>.035)continue
    const near=rules.filter(x=>Math.abs(x-f)<.028&&!used.has(x)).sort((u,v)=>Math.abs(u-expected)-Math.abs(v-expected))[0]
    if(near==null||Math.abs(near-expected)>.011)continue
    used.add(near);matched++
    tick[0]=k?b-near*(b-t):l+near*(r-l)
    if(Math.abs(near-f)*n>.2)changed++
   }
  }
  if(!matched)return toast('未找到匹配长线。请先添加基准，或手动调整。')
  if(changed){remember();panel.ticks=updates}
  get('#cRefs').checked=true;refresh()
  toast('匹配 '+matched+' 个基准，移动 '+changed+' 个'+(panel.logs?'，对数次网格命中 '+minor+' 条':'')+'。请核对后按轴拟合，量程尚未修改。')
 }
 function apply(k){
  const a='xy'[k],log=panel.logs.includes(a),points=panel.ticks[a].map(([p,v])=>[fraction(p,k),log?Math.log10(v):v])
  if(points.length<2||points.some(([x,y])=>!Number.isFinite(y)))return toast('至少需要两处有效基准，对数刻度必须大于零')
  const mean=j=>points.reduce((s,p)=>s+p[j],0)/points.length,x=mean(0),y=mean(1)
  const slope=points.reduce((s,[u,v])=>s+(u-x)*(v-y),0)/points.reduce((s,[u])=>s+(u-x)**2,0),b=y-slope*x
  const ends=[b,b+slope].map(v=>+(log?10**v:v).toPrecision(9))
  const residual=Math.max(...points.map(([u,v])=>Math.abs(u-(v-b)/slope)))
  if(!ends.every(Number.isFinite)||!(ends[1]>ends[0])||residual>.02)return toast('刻度顺序或残差异常，请检查轴类型、移除误读基准后重试')
  remember();panel.axes.splice(2*k,2,...ends);refresh()
  toast(points.length===2?'已应用两点映射，建议再用独立刻度核对':'已拟合，最大偏差为轴长的 '+fmt(residual*100)+'%')
 }
 function transform(c){
  const w=c.clientWidth,h=c.clientHeight,k=Math.min(w/focus[2],h/focus[3])*zoom
  return {w,h,k,ox:w/2-focus[0]*k,oy:h/2-focus[1]*k}
 }
 function paint(){
  if(!focus||!holder.isConnected)return
  const [l,t,r,b]=panel.box,[W,H]=dims()
  for(const c of canvases){
   const {w,h,k,ox,oy}=transform(c)
   if(!w||!h)continue
   const D=Math.min(devicePixelRatio,2)
   c.width=Math.round(w*D);c.height=Math.round(h*D)
   const ctx=c.getContext('2d')
   ctx.scale(D,D);ctx.fillStyle='#e2ebef';ctx.fillRect(0,0,w,h)
   ctx.translate(ox,oy);ctx.scale(k,k)
   if(img.naturalWidth)ctx.drawImage(img,0,0,W,H)
   if(c!==canvas)continue
   const dot=(x,y,n,col)=>{
    ctx.beginPath();ctx.arc(x,y,n/k,0,2*Math.PI)
    ctx.fillStyle=col;ctx.fill();ctx.strokeStyle='#fff';ctx.lineWidth=1.5/k;ctx.stroke()
   }
   ctx.strokeStyle='#098cae';ctx.lineWidth=1.6/k;ctx.strokeRect(l,t,r-l,b-t)
   if(get('#cRefs').checked){
    for(const a of ['x','y'])panel.ticks[a].forEach(([p,v],i)=>{
     const x=a==='x'?p:l,y=a==='y'?p:b
     ctx.strokeStyle='#166bb59c';ctx.lineWidth=1/k;ctx.setLineDash([4/k,4/k]);ctx.beginPath()
     ctx.moveTo(x,y);ctx.lineTo(a==='x'?x:r,a==='y'?y:t);ctx.stroke();ctx.setLineDash([])
     dot(x,y,5,'#166bb5')
    })
   }
   if(get('#cLines').checked){
    panel.lines.forEach(({xy},i)=>{
     if(!xy.length||get('#cSolo').checked&&i!==line)return
     ctx.lineWidth=(i===line?2.7:1.9)/k;ctx.strokeStyle=color(i);ctx.lineJoin='round'
     ctx.beginPath();for(const [x,y]of xy)ctx.lineTo(x,y);ctx.stroke()
     const [x,y]=xy[Math.floor((xy.length-1)*(.68+.05*(i%5)))]
     ctx.font='bold '+(12/k)+'px sans-serif';ctx.lineWidth=3/k;ctx.strokeStyle='white';ctx.fillStyle=color(i)
     ctx.strokeText(i+1,x,y-4/k);ctx.fillText(i+1,x,y-4/k)
     if(i===line&&['point','add'].includes(mode)){
      let prev=-Infinity
      xy.forEach(([u,v],j)=>{if((u-prev)*k>12||j===xy.length-1){dot(u,v,3,color(i));prev=u}})
      if(xy[selected])dot(...xy[selected],6,'#ed4e29')
     }
    })
   }
   if(mode==='frame')for(const x of [l,r])for(const y of [t,b])dot(x,y,6,'#007f70')
  }
 }
 const observer=new ResizeObserver(()=>holder.isConnected?paint():observer.disconnect())
 observer.observe(canvas)
 function pos(e){
  const c=e.currentTarget,rect=c.getBoundingClientRect(),{k,ox,oy}=transform(c)
  return [(e.clientX-rect.left-ox)/k,(e.clientY-rect.top-oy)/k]
 }
 function scaleBy(f,anchor=focus){
  const z=clamp(zoom*f,.25,20)
  for(const i of [0,1])focus[i]+=(anchor[i]-focus[i])*(1-zoom/z)
  zoom=z;paint()
 }
 function nearest(x,y,only,k){
  let dist=only?18:10,hit
  panel.lines.forEach(({xy},i)=>{
   if((only||get('#cSolo').checked)&&i!==line)return
   xy.forEach(([a,b],j)=>{const n=Math.hypot(a-x,b-y)*k;if(n<dist){dist=n;hit=[i,j]}})
  })
  return hit
 }
 function plus(){
  remember();line=panel.lines.length;selected=-1
  panel.lines.push({label:'曲线 '+(line+1),condition:'',method:'手动描点',issues:[],xy:[]})
  setMode('add');refresh()
 }
 function manualEdit(s){if(!s.method?.includes('手动'))s.method=(s.method||'')+' · 手动修正';delete s.confidence}
 for(const c of canvases){
  c.onwheel=e=>{if(!e.ctrlKey&&!e.shiftKey&&zoom===1&&c!==canvas)return;e.preventDefault();scaleBy(e.deltaY<0?1.18:1/1.18,pos(e))}
  c.onpointerdown=e=>{
   if(drag||busy||e.button!==0)return
   const [x,y]=pos(e),k=transform(c).k,[l,t,r,b]=panel.box
   c.setPointerCapture(e.pointerId)
   const start={pointer:e.pointerId,x,y,mode:c===canvas?mode:'pan',k}
   if(start.mode==='pan'){
    drag={...start,hit:c===canvas&&get('#cLines').checked?nearest(x,y,false,k):null};return
   }
   if(mode==='frame'){
    const a=Math.abs(x-l)<Math.abs(x-r)?l:r,h=Math.abs(y-t)<Math.abs(y-b)?t:b
    const corner=Math.hypot(x-a,y-h)*k<14
    drag={...start,old:[l,t,r,b],a:corner?(a===l?r:l):x,h:corner?(h===t?b:t):y}
    return
   }
   if(mode.startsWith('tick')){
    const a=mode==='tickX'?'x':'y',n=panel.ticks[a].findIndex(([p])=>Math.hypot(a==='x'?p-x:l-x,a==='y'?p-y:b-y)*k<13)
    if(n>=0){drag={...start,a,n};return}
    const p=a==='x'?x:y
    if(p<(a==='x'?l:t)||p>(a==='x'?r:b))return toast('请在图框内添加基准')
    const ans=prompt('输入该网格线对应的 '+a.toUpperCase()+' 刻度值',valid()?fmt(value(p,a==='x'?0:1)):'')
    if(ans===null)return
    if(num(ans)===null)return toast('请输入有效数字')
    remember();panel.ticks[a].push([p,num(ans)]);refresh();return
   }
   if(mode==='point'){
    const hit=nearest(x,y,true,k)
    if(!hit)return toast('请靠近当前选中曲线上的采样点，或使用补描点')
    selected=hit[1];c.focus({preventScroll:true});drag=start;paint();readPoint();return
   }
   if(x<l||x>r||y<t||y>b)return toast('请在坐标框内描点')
   if(!panel.lines.length)plus()
   const s=panel.lines[line]
   remember();const pt=[x,y];s.xy.push(pt);s.xy.sort((a,b)=>a[0]-b[0]);selected=s.xy.indexOf(pt)
   manualEdit(s);refresh()
  }
  c.onpointermove=e=>{
   const [x,y]=pos(e)
   get('#cRead').textContent=read([x,y])
   if(!drag||drag.pointer!==e.pointerId)return
   const {mode:m,a,h}=drag,[l,t,r,b]=panel.box,[W,H]=dims()
   if(!drag.moved){
    if(Math.hypot(x-drag.x,y-drag.y)*drag.k<2)return
    drag.moved=true
    if(m!=='pan')remember()
   }
   if(m==='pan'){focus[0]=clamp(focus[0]+drag.x-x,0,W);focus[1]=clamp(focus[1]+drag.y-y,0,H)}
   if(m==='frame'){
    const u=clamp(x,0,W),v=clamp(y,0,H)
    panel.box=[Math.min(a,u),Math.min(h,v),Math.max(a,u),Math.max(h,v)]
   }
   if(m.startsWith('tick'))panel.ticks[a][drag.n][0]=a==='x'?clamp(x,l,r):clamp(y,t,b)
   if(m==='point'){
    const s=panel.lines[line],pts=s.xy
    pts[selected]=[clamp(x,pts[selected-1]?.[0]??l,pts[selected+1]?.[0]??r),clamp(y,t,b)]
    manualEdit(s);readPoint()
   }
   paint()
  }
  c.onlostpointercapture=e=>{
   if(!drag||drag.pointer!==e.pointerId)return
   if(drag.mode==='pan'&&drag.hit&&!drag.moved){line=drag.hit[0];selected=-1}
   if(drag.mode==='frame'&&drag.moved){
    const [l,t,r,b]=panel.box
    if(r-l<5||b-t<5){panel.box=drag.old;toast('图框过小，请重新框选')}
    else{panel.ticks={x:[],y:[]};panel.issues=['图框已调整，请重新读取或核对坐标和曲线。']}
   }
   drag=null;refresh()
  }
 }
 canvas.onkeydown=e=>{
  if(mode!=='point'||drag||busy||selected<0)return
  const p=panel.lines[line]?.xy
  if(!p?.[selected])return
  const [l,t,r,b]=panel.box
  const shift={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]
  if(!shift)return
  e.preventDefault()
  const step=(e.shiftKey ? 0.1 : 1)/transform(canvas).k
  if(!e.repeat)remember()
  const [x,y]=p[selected]
  p[selected]=[clamp(x+step*shift[0],p[selected-1]?.[0]??l,p[selected+1]?.[0]??r),clamp(y+step*shift[1],t,b)]
  manualEdit(panel.lines[line]);refresh()
 }
 holder.onchange=e=>{
  const n=e.target,v=n.value,f=n.dataset
  if(n.id==='cList')return open(+v)
  if(n.id==='cPage')return
  if(n.type==='checkbox'){
   if(n.id==='cPair')get('.panes').classList.toggle('single',!n.checked)
   paint();return
  }
  remember()
  if(f.scale)panel.logs=all('[data-scale]').map(o=>o.value).join('')
  if(f.limit!=null)panel.axes[+f.limit]=num(v)
  if(valid())panel.issues=panel.issues.filter(m=>m!=='坐标范围待标定')
  if(f.field)panel[f.field]=v
  if(f.line){
   const s=panel.lines[line]
   s[f.line]=v;manualEdit(s)
   if(f.line==='label'&&v.trim())s.issues=(s.issues||[]).filter(m=>!m.includes('手动命名'))
  }
  if(f.tick){
   if(num(v)!==null)panel.ticks[f.tick[0]][+f.tick.slice(1)][1]=num(v)
   else toast('请输入有效刻度')
  }
  refresh()
 }
 async function request(action){
  if(action==='reset'&&!confirm(panel.id.startsWith('manual-')?'删除这张手动图及其曲线？':'清除此图的保存记录和草稿，恢复自动识别结果？'))return
  if(action==='trace'&&panel.lines.length&&!confirm('按现有图框重新分线会替换当前轨迹，可在保存前撤销。继续？'))return
  if(action==='save'&&!valid())return toast('请先填写递增范围，对数轴起点必须为正')
  if(action==='save'&&(!panel.lines.length||panel.lines.some(s=>s.xy.length<2)))return toast('请至少保留一条曲线，每条至少描两个不同横坐标的点')
  const id=panel.id
  busy=true;holder.inert=true
  get('#cState').textContent='正在处理…'
  try{
   const r=await api(url,{action,version:data.version,revision:data.revision,panel})
   if(!holder.isConnected)return
   data.revision=r.revision;chartDrafts312.get(device).revision=r.revision
   if(action==='save'||action==='reset'){
    drafts.delete(id)
    if(r.panel)entries[idx]=r.panel
    else entries.splice(idx,1)
    if(action==='save'){panel=structuredClone(r.panel);history=[];refresh()}
    else if(entries.length)open(Math.min(idx,entries.length-1))
    else manual(panel.p)
    toast(action==='save'?'整图已保存，可以导出 CSV':'已还原或移除手动图')
   }else{
    remember();panel=r.panel;drafts.set(panel.id,panel)
    selected=-1;line=0
    if(action==='calibrate')get('#cRefs').checked=true
    setMode('pan');refresh()
    toast(action==='calibrate'?'请核对量程、基准和坐标类型':panel.lines.length?'已更新轨迹，请核对分线和工况':'未提取到轨迹，可新建曲线手动补描')
   }
  }catch(e){toast(e.message)}
  finally{holder.inert=false;busy=false;state()}
 }
 holder.onclick=e=>{
  const b=e.target.closest('button')
  if(!b||busy)return
  const {act:a,pick,deltick}=b.dataset
  if(pick!=null){line=+pick;selected=-1;get('#cLines').checked=true;refresh();return}
  if(deltick){remember();panel.ticks[deltick[0]].splice(+deltick.slice(1),1);refresh();return}
  if(a in modes){setMode(a);return}
  if(['trace','calibrate','reset','save'].includes(a))return request(a)
  switch(a){
   case 'handoff':{
    const s=panel.lines[line],x=panel.xunit,y=panel.yunit
    if(!s||!valid())return toast('请先选线并完成标定')
    let k=panel.kind==='output'?'ID–VDS':panel.kind==='transfer'?'ID–VGS':panel.kind==='rds'?'RDS(on)':panel.kind==='qoss'?'Qoss':panel.kind==='eoss'?'Eoss':/^Coss$/i.test(s.label.trim())?'Coss':''
    const expected={'ID–VDS':'A','ID–VGS':'A','Coss':'pF','Qoss':'nC','Eoss':'μJ','RDS(on)':y==='×'?'×':'mΩ'}
    if(!k||y!==expected[k]||x!==(k==='RDS(on)'?'°C':'V'))return toast('该曲线类型或单位未接入工程模型。请保存整图并导出 CSV。')
    if(!confirm('将选中曲线送到传统标定页，核对类型、单位、量程及工况后另存。已有未保存的传统标定草稿可能被替换。继续？'))return
    const [W,H]=dims(),[l,t,r,b]=panel.box
    const pts=[],used=new Set(),step=Math.max(1,Math.ceil(s.xy.length/400))
    s.xy.forEach(([u,v],j)=>{
     if(j%step&&j!==s.xy.length-1)return
     const col=Math.round(u*Math.min(2.4,2600/Math.max(W,H)))
     if(!used.has(col)){pts.push([u/W,v/H]);used.add(col)}
    })
    if(pts.length<2)return toast('有效点不足，请先核对曲线')
    window.pending31={xy:[[l/W,b/H],[r/W,t/H],...pts],kind:k+'|'+y,axes:[...panel.axes],p:panel.p,logs:panel.logs,note:[s.label,s.condition||panel.condition].filter(Boolean).join(' · ').slice(0,100)}
    tab=7;render();break
   }
   case 'out':scaleBy(1/1.35);break
   case 'in':scaleBy(1.35);break
   case 'fit':fit();break
   case 'page':fit(true);break
   case 'prev':open(idx-1);break
   case 'next':open(idx+1);break
   case 'new':manual(+get('#cPage').value);break
   case 'snap':gridAlign();break
   case 'applyX':apply(0);break
   case 'applyY':apply(1);break
   case 'plus':plus();canvas.scrollIntoView({block:'nearest'});break
   case 'remove':remember();panel.lines.splice(line,1);selected=-1;refresh();break
   case 'drop':remember();panel.lines[line].xy.splice(selected,1);manualEdit(panel.lines[line]);selected=-1;refresh();break
   case 'undo':if(history.length){panel=history.pop();drafts.set(panel.id,panel);selected=-1;refresh()}break
  }
 }
 const target=jump?.fig&&entries.find(q=>String(q.fig)===jump.fig)||jump&&entries.find(q=>q.p===jump.p&&q.kind===jump.kind)||jump&&entries.find(q=>q.p===jump.p)||entries.find(q=>drafts.has(q.id))||entries.find(q=>q.saved)||entries.find(q=>q.lines?.length&&q.axes.every(Number.isFinite))||entries.find(q=>q.lines?.length)||entries[0]
 if(jump?.p&&!entries.some(q=>q.p===jump.p)&&jump.p>=1&&jump.p<=data.sizes.length)manual(jump.p)
 else if(target)open(entries.indexOf(target))
 else manual(jump?.p||1)
}
