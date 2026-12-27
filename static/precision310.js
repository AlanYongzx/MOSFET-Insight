'use strict'
// Fit pixel position as a function of the printed tick (or its logarithm).
function fit310(refs,axis,log,span){
 const data=refs.filter(v=>v.axis===axis&&!v.off).map(v=>({v,x:log?Math.log10(v.value):v.value,y:v.pos*span,w:v.source==='manual'?2:1}))
 if(data.length<2||data.some(q=>!Number.isFinite(q.x)))return null
 const tol=Math.max(1.6,span*.0008)
 let best=null
 for(const a of data)for(const b of data){
  if(b.x<=a.x)continue
  const k=(b.y-a.y)/(b.x-a.x)
  if((axis==='x'?k:-k)<=0)continue
  const group=data.filter(q=>Math.abs(q.y-a.y-k*(q.x-a.x))<=tol)
  const score=group.length*span*2+Math.abs(b.y-a.y)
  if(!best||best.score<score)best={score,group}
 }
 if(!best||best.group.length<=data.length/2)return null
 const g=best.group,sum=fn=>g.reduce((s,q)=>s+fn(q)*q.w,0)
 const xm=sum(q=>q.x)/sum(()=>1),ym=sum(q=>q.y)/sum(()=>1)
 const k=sum(q=>(q.x-xm)*(q.y-ym))/sum(q=>(q.x-xm)**2)
 if(!Number.isFinite(k)||Math.abs(k)<1e-14)return null
 const delta=q=>q.y-ym-k*(q.x-xm)
 const value=p=>log?10**(xm+(p*span-ym)/k):xm+(p*span-ym)/k
 const residual=new Map(data.map(q=>[q.v,delta(q)]))
 return {position:v=>(ym+k*((log?Math.log10(v):v)-xm))/span,value,residual,valid:new Set(g.map(q=>q.v)),n:g.length,total:data.length,rms:Math.sqrt(sum(q=>delta(q)**2)/sum(()=>1)),max:Math.max(...g.map(q=>Math.abs(delta(q))))}
}
function bounds310(f,ends,span,limits=[],log=false){
 return ends.map((p,i)=>{
  const old=limits[i],at=f.position(old)
  const printed=[...f.valid].find(v=>v.value===old&&Math.abs(v.pos-p)*span<=4&&Math.abs(f.residual.get(v))<=1.5)
  if(printed){ends[i]=printed.pos;return old}
  if(log&&old>0&&Math.abs(at-p)*span<=1.5)return old
  const edge=[...f.valid].filter(v=>Math.abs(v.pos-p)*span<=1.5&&Math.abs(f.residual.get(v))<=1.5).sort((a,b)=>Math.abs(a.pos-p)-Math.abs(b.pos-p))[0]
  return edge?edge.value:+f.value(p).toPrecision(9)
 })
}
function work310(){
 return `<div id="precision310">
 <div class="tools3 top310"><b>精密标定</b><button id="whole310">整页</button><button id="fit310">单图</button><button id="minus310">−</button><span id="scale310">100%</span><button id="zoom3">＋</button>
 <button id="pan310">平移</button><label><input id="snap310" type="checkbox" checked>吸附</label>
 <select id="mag310" aria-label="放大镜"><option value="0">放大镜 · Shift</option><option value="8">8× 放大镜</option><option value="16">16× 放大镜</option></select>
 <button id="panel310">基准点</button><button id="full310">全屏 F</button></div>
 <div class="tools3"><button class="primary3" id="lock310">锁定图框并描点</button><span id="flow310"></span><strong id="step3"></strong><button id="undo3">撤销</button><button id="redo310">重做</button><button id="delete310">删除点</button><button id="reset3">重置</button><button id="try3">预览</button><button id="save3" class="primary3" disabled>另存曲线</button></div>
 <div class="body310"><div class="stage310"><canvas id="paper3" tabindex="0" aria-label="精密标定画布，方向键微调，F 全屏"></canvas><canvas id="lens310" width="368" height="368" hidden></canvas></div>
 <div class="side310" id="side310"><div id="lockedNote310" hidden>图框已锁定。点击预览后选择分支，或切换至手动取点。</div>
 <div id="editor310" hidden><h3>曲线点 · 图框已锁定</h3>
 <div class="tools3"><button id="ll310">左下角</button><button id="ur310">右上角</button><button id="origin310">原点</button></div>
 <div class="pt310"><input type="number" step="any" id="newX310" placeholder="输入 X"><input type="number" step="any" id="newY310" placeholder="输入 Y"><button id="manual310">添加</button></div>
 <p>8 px 内吸附角点 · Alt 暂停。点击序号定位，修改数值后按 Enter。</p>
 <div class="pt310"><b>#</b><b id="xCol310">X</b><b id="yCol310">Y</b></div><div id="ptList310"></div></div><div id="cal310"><h3>坐标校准</h3><div id="quality310"></div><div class="limits310">${['X 起点','X 终点','Y 起点','Y 终点'].map((v,i)=>`<label>${v}<input type="number" step="any" data-limit="${i}"></label>`).join('')}</div>
 <p>选择基准后可拖动蓝点或修改数值。橙色为可疑点。残差以原页像素计。</p>
 <div class="tools3"><button id="addX310">＋ X</button><button id="addY310">＋ Y</button><button id="apply310" class="primary3">应用拟合</button></div>
 <label><input type="checkbox" id="grid310" checked> 叠加基准线</label><div id="refs310"></div>
 <p>请核对坐标类型与单位。两点只确定映射，无法独立检验残差。</p></div></div></div>
 <div class="bottom310"><span id="read310">滚轮缩放 · 中键或空格拖动平移</span><span id="hd310">原页</span></div>
 <div class="tools3" style="font-size:12px">按住点拖动，松开固定 · Alt 暂停吸附 · 方向键 1 px，Shift 0.1 px，Ctrl 10 px · 双击适配 · Esc 退出</div></div>`
}
function precision310(canvas,id,source,points,setPoints,split,invalidate,traces){
 const root=$('#precision310'),ctx=canvas.getContext('2d'),lens=$('#lens310'),side=$('#side310')
 let refs=[],active=null,adding='',pan=false,space=false,drag=null,mouse=null,undo=[],redo=[]
 let W=1,H=1,z=1,ox=0,oy=0,tile=null,controller,timer,focus='page',raf=0,shift=false
 const clamp=(n,a=0,b=1)=>Math.max(a,Math.min(b,n))
 const dims=()=>[W*z,W*z*source().naturalHeight/source().naturalWidth]
 const screen=([x,y])=>[ox+x*dims()[0],oy+y*dims()[1]]
 const at=([u,v])=>[(u-ox)/dims()[0],(v-oy)/dims()[1]]
 const axes=()=>[0,1,2,3].map(i=>num3('axis'+i))
 const setAxes=a=>a.forEach((v,i)=>$('#axis'+i).value=Number.isFinite(v)?v:'')
 const isLog=a=>val3('scale3').includes(a)
 const px=axis=>axis==='x'?source().naturalWidth:source().naturalHeight
 const fit=a=>fit310(refs,a,isLog(a),px(a))
 const refPoint=v=>v.axis==='x'?[v.pos,points()[0][1]]:[points()[0][0],v.pos]
 const rect=()=>[...points()[0],...points()[1]]
 let locked=false
 const lockBtn=$('#lock310'),editor=$('#editor310'),cal=$('#cal310')
 const validAxes=()=>{
  const [a,z,m,n]=axes()
  return axes().every(Number.isFinite)&&a<z&&m<n&&(!isLog('x')||a>0)&&(!isLog('y')||m>0)
 }
 function physical([x,y]){
  const [l,b,r,t]=rect(),[a,z,m,n]=axes()
  function value(u,v,k,f){
   if(f===0)return u
   if(f===1)return v
   const q=isLog(k)?u*(v/u)**f:u+(v-u)*f
   return Math.abs(q)<1e-14*Math.max(Math.abs(u),Math.abs(v))&&!isLog(k)?0:+q.toPrecision(14)
  }
  return [value(a,z,'x',(x-l)/(r-l)),value(m,n,'y',(b-y)/(b-t))]
 }
 function pagePoint(x,y){
  const [l,b,r,t]=rect(),[a,z,m,n]=axes()
  if(!(Number.isFinite(x)&&Number.isFinite(y)&&x>=a&&x<=z&&y>=m&&y<=n))return null
  return [x===a?l:x===z?r:l+(r-l)*relative(x,a,z,isLog('x')),y===m?b:y===n?t:b-(b-t)*relative(y,m,n,isLog('y'))]
 }
 function showMode(){
  if(points().length<2)locked=false
  const on=locked&&!split()
  lockBtn.disabled=points().length<2
  lockBtn.textContent=locked?'解锁图框':split()?'锁定图框':'锁定图框并描点'
  $('#scale3').disabled=locked
  cal.hidden=locked;editor.hidden=!on
  $('#flow310').textContent=points().length<2?'① 选择图表或点选两角':!locked?'② 核对坐标并锁定':traces().length?'④ 核对预览 → ⑤ 保存与导出':split()?'③ 预览并选择分支':'③ 描点 → 完成描点'
  $('#try3').textContent=on?'完成描点 · 预览':'预览'
  $('#lockedNote310').hidden=!locked||!split()
  if(!on)return
  const k=val3('kind3'),custom=k==='Custom|custom'
  $('#xCol310').textContent=custom?(val3('xname310')||'X')+' / '+val3('xunit310'):k.startsWith('ID')?k.slice(3,6)+' / V':k.startsWith('RDS')?'温度 / °C':k.startsWith('Z')?'时间 / s':'VDS / V'
  $('#yCol310').textContent=custom?(val3('yname310')||'Y')+' / '+val3('unit310'):k.startsWith('ID')?'ID / A':k.replace('|',' / ')
  $('#origin310').disabled=!pagePoint(0,0)
  $('#origin310').title=$('#origin310').disabled?'原点不在坐标范围内或使用对数轴':'添加 (0, 0)'
  $('#ptList310').innerHTML=points().slice(2).map((q,i)=>{
   const [x,y]=physical(q)
   return `<div class="pt310 ${active===i+2?'sel310':''}"><button data-pick="${i+2}">${i+1}</button><input type="number" step="any" aria-label="X${i+1}" data-i="${i+2}" data-j="0" value="${x}"><input type="number" step="any" aria-label="Y${i+1}" data-i="${i+2}" data-j="1" value="${y}"><button title="删除" data-drop="${i+2}">×</button></div>`
  }).join('')||'<p>点击原图添加点，或输入坐标。允许与图框角点重合。</p>'
 }
 function toggleLock(){
  const [l,b,r,t]=rect()
  if(!locked&&(!validAxes()||r<=l||b<=t))return toast('请检查两角、轴范围和对数刻度')
  if(!locked&&points().slice(2).some(([x,y])=>x<l||x>r||y<t||y>b))return toast('有曲线点在图框外，请先调整图框或撤销')
  locked=!locked;active=null;adding='';drag=null;pan=false;$('#pan310').classList.remove('active310')
  side.hidden=false;side.scrollTop=0;quality();draw();canvas.focus({preventScroll:true})
 }
 lockBtn.onclick=toggleLock
 function insert(q,i=null){
  if(!q||!locked||split())return toast('请输入图框范围内的坐标')
  const xy=points()
  if(i==null&&xy.length>=500)return toast('最多 498 个锚点')
  if(xy.some((v,j)=>j>=2&&j!==i&&Math.abs(v[0]-q[0])<1e-13))return toast('该 X 已有数据点，请直接编辑')
  remember();active=i??xy.length;xy[active]=[...q];changed()
  canvas.focus({preventScroll:true})
 }
 $('#ll310').onclick=()=>insert(points()[0])
 $('#ur310').onclick=()=>insert(points()[1])
 $('#origin310').onclick=()=>insert(pagePoint(0,0))
 $('#manual310').onclick=()=>insert(pagePoint(num3('newX310'),num3('newY310')))
 editor.onclick=e=>{
  const {pick,drop}=e.target.dataset
  if(drop){active=+drop;remove()}
  if(pick){
   active=+pick;mouse=screen(points()[active])
   if(mouse[0]<10||mouse[0]>W-10||mouse[1]<10||mouse[1]>H-10){
    focus='free';ox+=W/2-mouse[0];oy+=H/2-mouse[1];view();mouse=screen(points()[active])
   }
   showMode();draw();canvas.focus({preventScroll:true})
  }
 }
 editor.onchange=e=>{
  const {i,j}=e.target.dataset
  if(!i)return
  const v=physical(points()[+i]);v[+j]=e.target.valueAsNumber
  insert(pagePoint(...v),+i);showMode()
 }
 function nearCorner(p){
  if(!locked||split())return null
  const [l,b,r,t]=rect()
  const corners=[[l,b],[r,t],[l,t],[r,b]]
  const i=corners.findIndex(q=>{const [x,y]=screen(q);return Math.hypot(x-p[0],y-p[1])<=8})
  return i<0?null:{q:corners[i],name:['左下角','右上角','左上角','右下角'][i]}
 }
 function bound(q){
  if(!locked)return q
  const [l,b,r,t]=rect()
  return [clamp(q[0],l,r),clamp(q[1],t,b)]
 }

 const snapshot=()=>structuredClone({xy:points(),refs,active,locked,axes:axes(),logs:val3('scale3'),mode:val3('mode3')})
 function remember(){undo.push(snapshot());if(undo.length>80)undo.shift();redo=[]}
 function history(a,b){
  if(!a.length)return
  b.push(snapshot());const q=a.pop();refs=q.refs;locked=q.locked;active=q.active;$('#scale3').value=q.logs;$('#mode3').value=q.mode;setPoints(q.xy);setAxes(q.axes);changed()
 }
 function changed(){invalidate()}
 function quality(){
  showMode()
  document.querySelectorAll("[id^=axis]").forEach(el=>{if(/^axis[0-3]$/.test(el.id))el.disabled=locked})
  const X=fit('x'),Y=fit('y')
  const summary=(key,f)=>!f?key+' · 基准不足或冲突':key+' · '+f.n+'/'+f.total+(f.n===2?' 仅两点':'　RMS '+f.rms.toFixed(2)+' px<br>最大残差 '+f.max.toFixed(2)+' px')
  side.querySelectorAll("[data-limit]").forEach((el,i)=>{if(document.activeElement!==el)el.value=val3("axis"+i)})
  const xy=points()
  let text=summary('X',X)+'<br>'+summary('Y',Y)
  if(xy.length>=2&&source().naturalWidth){
   const [l,b,r,t]=rect(),[w,h]=dims(),a=axes()
   const dy=Math.abs((b-t)*h)
   if(dy>0)text+='<br>图框 '+Math.round((r-l)*w)+' × '+Math.round(dy)+' px'
   if(dy>0&&a[3]>a[2]&&(!isLog('y')||a[2]>0))text+='<br>纵向 1 屏幕像素 ≈ '+(isLog('y')?((Math.pow(a[3]/a[2],1/dy)-1)*100).toPrecision(3)+'%':pretty3((a[3]-a[2])/dy)+' 纵轴单位')
  }
  $('#quality310').innerHTML=text
  $('#apply310').disabled=(!X&&!Y)||xy.length<2
  $('#refs310').innerHTML=refs.map((v,i)=>{
   const f=v.axis==='x'?X:Y,e=f?.residual.get(v)
   return `<div class="r310 ${f&&!v.off&&!f.valid.has(v)?'bad310':''} ${active==='r'+i?'sel310':''}"><input type="checkbox" title="参与拟合" data-on="${i}" ${v.off?'':'checked'}><button data-ref="${i}">${v.axis.toUpperCase()}${i+1}</button><input type="number" step="any" title="刻度值" data-num="${i}" value="${Number(v.value)}"><small>${e==null?'—':e.toFixed(2)}</small></div>`
  }).join('')||'<p>自动识别图框后加载文字与网格匹配的基准。也可在已有图框中添加已知刻度。</p>'
 }
 side.oninput=e=>e.stopPropagation()
 side.onchange=e=>{
  const d=e.target.dataset
  if(d.limit!=null){remember();$("#axis"+d.limit).value=e.target.value;changed();return}
  if(d.num!=null||d.on!=null){
   const i=+(d.num??d.on)
   if(d.num!=null&&!Number.isFinite(e.target.valueAsNumber)){quality();return}
   remember();active='r'+i
   if(d.num!=null)refs[i].value=e.target.valueAsNumber
   else refs[i].off=!e.target.checked
   changed();return
  }
  draw()
 }
 side.onclick=e=>{if(e.target.dataset.ref!=null){active='r'+e.target.dataset.ref;canvas.focus({preventScroll:true});quality();draw()}}
 $('#apply310').onclick=()=>{
  const a=axes(),[l,b,r,t]=rect(),box=structuredClone(points())
  for(const key of ['x','y']){
   const f=fit(key);if(!f)continue
   const j=key==='x'?0:1,ends=j?[b,t]:[l,r]
   const values=bounds310(f,ends,px(key),a.slice(2*j,2*j+2),isLog(key))
   if((ends[1]-ends[0])*(j?-1:1)<=0)return toast('请检查图框范围')
   ends.forEach((v,i)=>box[i][j]=v)
   if(!values.every(Number.isFinite)||values[0]>=values[1]||(isLog(key)&&values[0]<=0)||(values[0]<0&&!isExtra310()&&(key==='y'||!val3('kind3').startsWith('RDS'))))return toast('请检查基准点与图框方向')
   a.splice(key==='x'?0:2,2,...values)
  }
  remember();setPoints(box);setAxes(a);changed();toast('已对齐边界并更新坐标范围，请核对后预览')
 }
 function cancelHD(){clearTimeout(timer);controller?.abort()}
 function requestHD(){
  cancelHD()
  if(!source()?.naturalWidth)return
  const [w,h]=dims(),[l,t]=at([0,0]).map(v=>clamp(v)),[r,b]=at([W,H]).map(v=>clamp(v))
  if(l>=r||t>=b)return
  const scale=Math.min(100000,w*Math.max(devicePixelRatio,1.65))
  $('#hd310').textContent='渲染可见区域…'
  timer=setTimeout(async()=>{
   const job=controller=new AbortController()
   try{
    const resp=await fetch('/tile310/'+id+'/'+num3('pg3')+'?'+new URLSearchParams({l,t,r,b,s:scale}),{signal:job.signal})
    if(!resp.ok)throw Error()
    const img=await createImageBitmap(await resp.blob())
    if(job.signal.aborted||!canvas.isConnected){img.close();return}
    tile?.img.close();tile={img,box:JSON.parse(resp.headers.get('X-Region'))}
    $('#hd310').textContent='局部渲染 '+img.width+' × '+img.height
    draw()
   }catch(e){if(!job.signal.aborted)$('#hd310').textContent='暂用原页分辨率'}
  },140)
 }
 function view(){
  ox=clamp(ox,30-dims()[0],W-30);oy=clamp(oy,30-dims()[1],H-30)
  $('#scale310').textContent=Math.round(z*100)+'%'
  draw()
  // Keep the focused tick input alive while zoom/resize redraws the plot.
  if(!document.activeElement?.matches('#refs310 input[type=number]'))quality()
  requestHD()
 }
 function zoom(f,p=[W/2,H/2]){
  if(!source()?.naturalWidth)return
  focus='free';const q=at(p);z=clamp(z*f,.25,16)
  ox=p[0]-q[0]*dims()[0];oy=p[1]-q[1]*dims()[1];view()
 }
 function fitView(single){
  if(!source()?.naturalWidth)return
  const [l,b,r,t]=single&&points().length>=2?rect():[0,1,1,0]
  focus=single&&points().length>=2?'single':'page'
  z=clamp(Math.min(1/Math.max(.001,r-l),H*px('x')/W/px('y')/Math.max(.001,b-t))*(focus==='single'?.82:.98),.25,16)
  ox=(W-(r+l)*dims()[0])/2;oy=(H-(b+t)*dims()[1])/2;view()
 }
 function backdrop(c){
  const [w,h]=dims()
  c.drawImage(source(),ox,oy,w,h)
  if(tile){
   const [x,y,a,b]=tile.box
   c.drawImage(tile.img,ox+x*w,oy+y*h,a*w,b*h)
  }
 }
 function draw(){
  if(!raf)raf=requestAnimationFrame(()=>{raf=0;render310()})
 }
 function render310(){
  if(!canvas.isConnected||!source()?.naturalWidth){ctx.clearRect(0,0,canvas.width,canvas.height);return}
  ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);ctx.clearRect(0,0,W,H)
  backdrop(ctx)
  const xy=points()
  function line(a,b,color,width=1){
   ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke()
  }
  function dot(p,color,sel){
   ctx.beginPath();ctx.arc(...p,sel?7:4.5,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();ctx.lineWidth=1.5;ctx.strokeStyle='white';ctx.stroke()
   if(sel){ctx.strokeStyle='#132e45';ctx.beginPath();ctx.arc(...p,9,0,Math.PI*2);ctx.stroke()}
  }
  if(xy.length>=2){
   const [l,b]=screen(xy[0]),[r,t]=screen(xy[1])
   ctx.strokeStyle='#008f92';ctx.lineWidth=1.5;ctx.strokeRect(l,t,r-l,b-t)
   if(!locked&&$('#grid310').checked){
    const fits={x:fit('x'),y:fit('y')}
    refs.forEach((v,i)=>{
     if(v.off)return
     const [x,y]=screen(refPoint(v)),h=v.axis==='x',f=fits[v.axis]
     const color=f&&!f.valid.has(v)?'#de591d':'#2669bd'
     ctx.setLineDash([4,5]);line([x,y],h?[x,t]:[r,y],color+'99');ctx.setLineDash([])
     ctx.save();ctx.translate(...(h?[x,b+12]:[l-12,y]));ctx.rotate(Math.PI/4)
     ctx.fillStyle=color;ctx.fillRect(-4,-4,8,8);ctx.strokeStyle=active==='r'+i?'#112838':'white';ctx.strokeRect(-4,-4,8,8);ctx.restore()
    })
   }
  }
  traces().forEach((trace,i)=>{
   const [l,t,r,b]=trace.box,[a,z,m,n]=trace.axes
   ctx.beginPath();ctx.strokeStyle=traces().length===1?'#ff5a14':['#df407c','#009a97','#7852db','#e58923'][i%4];ctx.lineWidth=2
   for(const [x,y] of trace.points)ctx.lineTo(...screen([(l+(r-l)*relative(x,a,z,trace.logs.includes('x')))/trace.size[0],(b-(b-t)*relative(y,m,n,trace.logs.includes('y')))/trace.size[1]]))
   ctx.stroke()
  })
  xy.forEach((v,i)=>{
   const [x,y]=screen(v)
   if(i>=2){dot([x,y],'#d33372',active===i);return}
   ctx.strokeStyle=active===i?'#003f45':'#008f89';ctx.lineWidth=2;ctx.strokeRect(x-10,y-10,20,20)
  })
  const mag=+val3('mag310')||(shift?8:0)
  lens.hidden=!mag||!mouse
  if(mouse){
   const [x,y]=mouse
   if(!pan&&!space){line([0,y],[W,y],'#23476055');line([x,0],[x,H],'#23476055')}
   if(mag){
    lens.style.left=(x>W/2?10:W-198)+'px';lens.style.top='12px'
    const c=lens.getContext('2d')
    c.setTransform(2*mag,0,0,2*mag,184-2*mag*x,184-2*mag*y);c.clearRect(x-100,y-100,200,200);backdrop(c)
    c.resetTransform();c.strokeStyle='#e13551';c.lineWidth=2;c.beginPath();c.moveTo(184,0);c.lineTo(184,368);c.moveTo(0,184);c.lineTo(368,184);c.stroke()
   }
  }
 }

 const patch=document.createElement('canvas');patch.width=patch.height=33
 const pc=patch.getContext('2d',{willReadFrequently:true})
 function snap(p,type){
  pc.setTransform(1,0,0,1,16-p[0],16-p[1]);pc.fillStyle='white';pc.fillRect(p[0]-16,p[1]-16,33,33);backdrop(pc)
  const data=pc.getImageData(0,0,33,33).data
  function ink(x,y){const i=4*(y*33+x);return Math.max(0,225-Math.min(data[i],data[i+1],data[i+2]))}
  function peak(horizontal){
   const scores=[]
   for(let j=0;j<33;j++){
    let sum=0
    for(let i=0;i<33;i++)sum+=horizontal?ink(i,j):ink(j,i)
    scores.push(sum)
   }
   let k=16,score=0
   for(let i=9;i<=23;i++)if(scores[i]>(type==='curve'?360:680)&&scores[i]/(1+Math.abs(i-16)*.22)>score){k=i;score=scores[i]/(1+Math.abs(i-16)*.22)}
   if(!score)return 0
   let mass=0,sum=0
   for(let i=k-2;i<=k+2;i++){mass+=scores[i];sum+=(i-16)*scores[i]}
   return sum/mass
  }
  return [p[0]+(type==='curve'?0:peak(false)),p[1]+peak(true)]
 }
 const pos=e=>{const box=canvas.getBoundingClientRect();return [e.clientX-box.left,e.clientY-box.top]}
 function hit(p){
  let key=null,d=11
  function test(q,i){const v=Math.hypot(p[0]-q[0],p[1]-q[1]);if(v<d){key=i;d=v}}
  points().forEach((q,i)=>{if((i>=2)===locked)test(screen(q),i)})
  if(!locked&&points().length>=2&&$('#grid310').checked)refs.forEach((v,i)=>{
   if(v.off)return
   const q=screen(refPoint(v));q[v.axis==='x'?1:0]+=v.axis==='x'?12:-12;test(q,'r'+i)
  })
  return key
 }
 function move(q){
  if(typeof active==='string'){
   const v=refs[+active.slice(1)]
   if(v){v.pos=clamp(q[v.axis==='x'?0:1]);v.source='manual'}
  }else if(active!=null&&points()[active])points()[active]=bound(q.map(v=>clamp(v)))
  changed()
 }
 function pointer(p,alt){
  const q=at(p),a=axes()
  let text='原页 '+(q[0]*px('x')).toFixed(2)+' , '+(q[1]*px('y')).toFixed(2)+' px'
  if(points().length>=2){
   const [l,b,r,t]=rect()
   const val=(u,v,x,k)=>pretty3(isLog(k)?u*(v/u)**x:u+(v-u)*x)
   text+='　X '+val(a[0],a[1],(q[0]-l)/(r-l),'x')+'　Y '+val(a[2],a[3],(b-q[1])/(b-t),'y')
  }
  $('#read310').textContent=adding?'请点击 '+adding.toUpperCase()+' 轴已知刻度的位置':text+(alt?' · 自由':'')
 }
 canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-clamp(e.deltaY,-180,180)*.002),pos(e)) }
 let lastTap=null
 canvas.ondblclick=e=>{
  if(lastTap&&performance.now()-lastTap.time<550&&Math.hypot(lastTap.x-e.clientX,lastTap.y-e.clientY)<6&&points().length===lastTap.count)history(undo,redo)
  lastTap=null;fitView(true)
 }
 canvas.onpointerdown=e=>{
  if(drag||!source()?.naturalWidth||![0,1].includes(e.button))return
  e.preventDefault();canvas.focus({preventScroll:true})
  const p=pos(e),hand=space||pan||e.button===1,key=hand||adding?null:hit(p)
  canvas.setPointerCapture(e.pointerId)
  drag={id:e.pointerId,p,ox,oy,hand,key,moved:false}
  if(hand){canvas.style.cursor='grabbing';return}
  active=key;quality();draw()
 }
 canvas.onpointermove=e=>{
  if(!source()?.naturalWidth)return
  const p=pos(e);mouse=p;shift=e.shiftKey
  canvas.style.cursor=drag?.hand?'grabbing':space||pan?'grab':hit(p)!=null?'move':'crosshair'
  if(drag&&drag.id===e.pointerId){
   const dx=p[0]-drag.p[0],dy=p[1]-drag.p[1]
   if(!drag.moved&&Math.hypot(dx,dy)>2){
    if(drag.key!=null)remember()
    drag.moved=true
   }
   if(drag.moved&&drag.hand){focus='free';ox=drag.ox+dx;oy=drag.oy+dy;view()}
   else if(drag.moved&&drag.key!=null){
    const ref=typeof active==='string'
    const a=ref?refs[+active.slice(1)].axis:''
    const u=[p[0]+(a==='y'?12:0),p[1]-(a==='x'?12:0)]
    mouse=e.altKey||!$('#snap310').checked?u:snap(u,active>=2?'curve':'grid')
    const corner=!e.altKey&&$('#snap310').checked?nearCorner(u):null
    move(corner?corner.q:at(mouse))
   }
  }
  const near=!e.altKey&&$('#snap310').checked&&!drag?.hand?nearCorner(p):null
  if(near){
   mouse=screen(near.q)
   $('#read310').textContent='吸附'+near.name+' · X / Y  '+physical(near.q).join(' , ')+' · Alt 自由定位'
  }else pointer(mouse,e.altKey)
  draw()
 }
 canvas.onpointerup=e=>{
  if(!drag||drag.id!==e.pointerId)return
  const d=drag;drag=null
  canvas.style.cursor=pan?'grab':'crosshair'
  if(d.hand||d.moved||d.key!=null||e.detail>1)return
  const p=pos(e)
  const raw=at(p)
  if(raw.some(v=>v<0||v>1))return
  const xy=points()
  const u=e.altKey||!$('#snap310').checked?p:snap(p,xy.length<2||adding?'grid':'curve')
  const q=at(u).map(v=>clamp(v))
  if(adding){
   remember();const axis=adding;adding=''
   const i=refs.length
   refs.push({axis,pos:q[axis==='x'?0:1],value:0,source:'manual',off:true})
   active='r'+i;changed()
   const input=side.querySelector('[data-num="'+i+'"]');input.focus();input.select()
   toast('填写刻度后勾选参与拟合');return
  }
  if(xy.length>=2){
   if(split())return
   if(!locked)return toast('请先锁定图框再描点')
   const corner=!e.altKey&&$('#snap310').checked?nearCorner(p):null
   const [l,b,r,t]=rect()
   if(!corner&&(raw[0]<l||raw[0]>r||raw[1]<t||raw[1]>b))return toast('请在图框内描点')
   const count=xy.length;insert(corner?corner.q:bound(q))
   if(xy.length>count)lastTap={time:performance.now(),x:e.clientX,y:e.clientY,count:xy.length}
   return
  }
  if(xy.length===1&&(q[0]<=xy[0][0]||q[1]>=xy[0][1]))return toast('第二点应在第一点右上方')
  remember();active=xy.length;xy.push(q);lastTap={time:performance.now(),x:e.clientX,y:e.clientY,count:xy.length};mouse=u;changed()
 }
 canvas.onpointercancel=canvas.onlostpointercapture=()=>{drag=null}
 canvas.onpointerleave=()=>{if(!drag){mouse=null;draw()}}
 function remove(){
  if(active==null||locked&&!(active>=2))return
  remember()
  if(typeof active==='string')refs.splice(+active.slice(1),1)
  else if(active<2){if(points().length>2&&!confirm('删除图框角点也会清除曲线锚点，可撤销。继续？'))return;setPoints(points().slice(0,active));refs=[]}
  else points().splice(active,1)
  active=null;changed()
 }
 $('#delete310').onclick=remove
 $('#undo3').onclick=()=>history(undo,redo);$('#redo310').onclick=()=>history(redo,undo)
 $('#reset3').onclick=()=>{remember();setPoints([]);refs=[];adding='';active=null;changed()}
 $('#whole310').onclick=()=>fitView(false);$('#fit310').onclick=()=>fitView(true)
 $('#minus310').onclick=()=>zoom(1/1.35);$('#zoom3').onclick=()=>zoom(1.35)
 $('#panel310').onclick=()=>{side.hidden=!side.hidden}
 $('#pan310').onclick=()=>{pan=!pan;$('#pan310').classList.toggle('active310',pan);canvas.style.cursor=pan?'grab':'crosshair'}
 for(const a of ['X','Y'])$('#add'+a+'310').onclick=()=>{
  if(points().length<2)return toast('请先选定图框')
  adding=a.toLowerCase();pan=false;$('#pan310').classList.remove('active310')
  $('#read310').textContent='点击 '+a+' 轴已知刻度，Esc 取消';canvas.focus({preventScroll:true})
 }
 $('#mag310').onchange=draw
 $('#mag310').oninput=$('#snap310').oninput=e=>e.stopPropagation()
 const slots=['mode3','scale3','kind3','note3'].map(id=>{
  const label=$('#'+id).parentNode,slot=document.createComment(id)
  label.before(slot);return {label,slot}
 })
 const full=()=>{const f=root.classList.toggle('full310')
  for(const {label,slot} of slots){
   if(f)$('#step3').before(label);else slot.after(label)
  }
  $('#full310').textContent=f?'退出全屏':'全屏 F';if(focus==='free')focus=points().length>=2?'single':'page';canvas.focus({preventScroll:true});if(!f)root.scrollIntoView({block:'center'})}
 $('#full310').onclick=full
 const ac=new AbortController()
 window.addEventListener('keydown',e=>{
  if(!root.isConnected||!root.getClientRects().length||e.repeat&&e.key.toLowerCase()==="f")return
  if(e.key==='Enter'&&e.target.matches('#editor310 input')){e.target.blur();return}
  if(e.key!=='Escape'&&/INPUT|TEXTAREA|SELECT/.test(e.target.tagName))return
  if(e.key==='Escape'){if(adding)adding='';else if(root.classList.contains('full310'))full();else active=null;draw();return}
  if(e.key==='Shift'){shift=true;draw();return}
  if(e.key===' '&&e.target.tagName!=='BUTTON'){space=true;e.preventDefault();return}
  if(e.key.toLowerCase()==='f'&&!e.ctrlKey&&!e.metaKey){full();return}
  if((e.ctrlKey||e.metaKey)&&['z','y'].includes(e.key.toLowerCase())){e.preventDefault();if(e.key.toLowerCase()==='z'&&!e.shiftKey)history(undo,redo);else history(redo,undo);return}
  if(active==null||drag||locked&&!(active>=2))return
  if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();remove();return}
  const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]
  if(!delta)return
  const v=typeof active==='string'?refs[+active.slice(1)]:null
  const pt=v?refPoint(v):points()[active]
  if(!pt){active=null;return}
  e.preventDefault();remember()
  const q=pt.map((n,i)=>n+delta[i]*(e.shiftKey?.1:e.ctrlKey?10:1)/px(i?'y':'x'))
  move(q);mouse=screen(q);pointer(mouse,true);draw()
 },{signal:ac.signal})
 window.addEventListener('keyup',e=>{if(e.key===' ')space=false;if(e.key==='Shift'){shift=false;draw()}},{signal:ac.signal})
 window.addEventListener('blur',()=>{space=shift=false;drag=null;draw()},{signal:ac.signal})
 const ro=new ResizeObserver(()=>{
  if(!canvas.isConnected){ac.abort();ro.disconnect();cancelHD();tile?.img.close();return}
  const prev=[W,H];W=canvas.clientWidth;H=canvas.clientHeight
  if(!W||!H)return
  canvas.width=Math.round(W*Math.min(devicePixelRatio,2));canvas.height=Math.round(H*Math.min(devicePixelRatio,2))
  if(focus!=='free')fitView(focus==='single')
  else{z*=prev[0]/W;ox+=(W-prev[0])/2;oy+=(H-prev[1])/2;view()}
 })
 ro.observe(canvas)
 return {draw,quality,refresh:()=>{active=null;quality();draw()},locked:()=>locked,refs:()=>refs,reset(data=[],lockState){
  locked=(lockState??(points().length>2))&&points().length>=2&&validAxes();lastTap=null;drag=null;cancelHD();tile?.img.close();tile=null;refs=structuredClone(data);active=null;undo=[];redo=[];adding='';mouse=null
  fitView(points().length>=2);quality();draw()
 }}
}


