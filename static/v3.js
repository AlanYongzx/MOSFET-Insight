'use strict'
const field3=(id,title,v,type='number')=>`<label>${title}<input id="${id}" type="${type}" step="any" value="${esc(v)}"></label>`
const options3=(id,title,items)=>`<label>${title}<select id="${id}">${items.map(([v,t])=>`<option value="${esc(v)}">${esc(t)}</option>`).join('')}</select></label>`
const val3=id=>$('#'+id).value
const num3=id=>$('#'+id).valueAsNumber
const pretty3=x=>Number.isFinite(x)?+x.toPrecision(5):'—'
function download3(name,rows){
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(row=>row.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv'}))
 link.download=name+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
async function studioView(initial){
 const area=$('#view'),id=d.id
 area.innerHTML='<div class="panel lab">读取图页…</div>'
 const url='/studio/'+id
 const data=await api('/curves/'+id).catch(e=>toast(e.message))
 if(!data||!area.isConnected)return
 const saved=data.custom
 area.innerHTML=`<div class="panel lab">
 <div class="between"><h2>曲线标定</h2><button data-tab="4">查看曲线与导出 ↗</button></div>
 <div class="fields">${options3('saved3','本地标定',[['','新建曲线'],...saved.map(({n,cfg})=>[n,'P.'+cfg.p+' '+cfg.kind+' '+cfg.note])])}
 <button id="del3">删除标定</button>${field3('pg3','页码 / '+d.pages,data.series[0]?.p||1)}
 ${options3('kind3','参数 / 单位',['RDS(on)|×','RDS(on)|mΩ','Coss|pF','Qoss|nC','Eoss|μJ'].map(s=>[s,s.replace('|',' · ')]))}
 ${field3('note3','条件（归一化请填 VGS）','','text')}</div>
 <div class="fields">${['X 起点','X 终点','Y 起点','Y 终点'].map((s,i)=>field3('axis'+i,s,[-50,175,0,2][i])).join('')}
 ${options3('scale3','横轴 °C 或 V',[['','均为线性'],['x','X 对数'],['y','Y 对数'],['xy','双对数']])}
 ${options3('mode3','取点方式',[[1,'自动追踪'],[2,'框选多曲线'],[0,'手动取点']])}</div>
 <div id="split32" hidden><label><input id="fix32" type="checkbox" checked> 修正短缺口和局部尖峰</label> <select id="branch32"></select><p>填写坐标与刻度，点图框左下、右上后预览。从上到下按中位高度编号，请按图例核对橙线，交叉处可能串线。</p></div>
 <div class="tools3"><strong id="step3"></strong><button id="undo3">撤销</button><button id="reset3">重置</button><button id="zoom3">缩放</button><button id="try3">预览</button><button id="save3" class="primary3" disabled>另存曲线</button></div>
 <div class="sheet3"><canvas id="paper3"></canvas></div>
 <p id="normal32">先填图框边界值，依次点左下角、右上角，再点目标曲线两端。交叉或陡峭处可补点。预览橙线核对后另存，Coss 同步生成积分曲线。</p></div>`
 const canvas=$('#paper3'),ctx=canvas.getContext('2d')
 let img,xy=[],rev=0,branches=[]
 const split=()=>val3('mode3')==='2',select=$('#branch32')
 select.onchange=()=>paint(branches[select.value],true)
 function paint(curve,preview=false){
  if(!area.isConnected)return
  $('#split32').hidden=!split()
  $('#normal32').hidden=split()
  if(!preview){branches=[];select.innerHTML='<option value="">预览后选择分支</option>'}
  $('#save3').disabled=(split()&&!preview)||!curve||!!curve?.method?.startsWith('自动识别')
  $('#step3').textContent=curve?.method?.startsWith('自动识别')?'请先预览并核对，再另存':curve?'已提取 '+curve.points.length+' 点，请核对橙线':['① 点图框左下角','② 点图框右上角','③ 点曲线起点','④ 点曲线终点'][xy.length]||'补充锚点或预览'
  if(split()&&xy.length>=2)$('#step3').textContent=curve?'请核对橙线 · 检出 '+curve.changes.length+' 个可疑点':branches.length?'请选择分支并核对':'点击预览分离曲线'
  if(!img?.naturalWidth)return
  const w=canvas.width,h=canvas.height
  ctx.drawImage(img,0,0)
  ctx.strokeStyle='#008f92';ctx.lineWidth=3
  if(xy.length>=2)ctx.strokeRect(xy[0][0]*w,xy[0][1]*h,(xy[1][0]-xy[0][0])*w,(xy[1][1]-xy[0][1])*h)
  for(const trace of curve?[curve]:branches){
   const [l,t,r,b]=trace.box,[a,z,m,n]=trace.axes
   ctx.beginPath();ctx.strokeStyle=curve?'#ff5a14':['#df407c','#009a97','#7852db','#e58923'][branches.indexOf(trace)%4]
   for(const [x,y] of trace.points)ctx.lineTo(w*(l+(r-l)*relative(x,a,z,trace.logs.includes('x')))/curve.size[0],h*(b-(b-t)*relative(y,m,n,trace.logs.includes('y')))/curve.size[1])
   ctx.stroke()
  }
  xy.forEach(([x,y],i)=>{ctx.beginPath();ctx.fillStyle=i<2?'#00958b':'#d33372';ctx.arc(x*w,y*h,6,0,7);ctx.fill()})
 }
 function load(c){
  rev++;xy=c?.xy?c.xy.slice():[]
  img=new Image();canvas.width=1
  img.onload=e=>{if(!area.isConnected||e.target!==img)return;canvas.width=img.width;canvas.height=img.height;paint(c?.source||c&&data.series.find(s=>s.custom===+val3('saved3')))}
  img.onerror=()=>toast('请检查页码')
  img.src='/doc/'+id+'/'+num3('pg3');paint()
 }
 area.oninput=e=>{if(!['saved3','branch32'].includes(e.target.id)){if(split())xy=xy.slice(0,2);rev++;paint()}}
 $('#pg3').onchange=()=>load()
 $('#saved3').onchange=()=>{
  const c=saved.find(s=>s.n===+val3('saved3'))?.cfg
  if(c){$('#pg3').value=c.p;$('#kind3').value=c.kind;$('#scale3').value=c.logs;$('#mode3').value=c.split?2:+c.auto;$('#fix32').checked=c.fix!==false;$('#note3').value=c.note;c.axes.forEach((v,i)=>$('#axis'+i).value=v)}
  load(c)
 }
 canvas.onclick=e=>{if(img.naturalWidth&&(!split()||xy.length<2)){rev++;xy.push([e.offsetX/canvas.clientWidth,e.offsetY/canvas.clientHeight]);paint()}}
 $('#undo3').onclick=()=>{rev++;xy.pop();paint()}
 $('#reset3').onclick=()=>{rev++;xy=[];paint()}
 $('#zoom3').onclick=()=>canvas.classList.toggle('zoom3')
 $('#del3').onclick=async()=>{if(+val3('saved3')&&confirm('删除该标定及关联积分结果？')){await api(url,{delete:+val3('saved3')});if(area.isConnected)studioView()}}
 async function run(save){
  const token=++rev
  try{
   const cfg={save,xy,kind:val3('kind3'),p:num3('pg3'),note:val3('note3'),logs:val3('scale3'),axes:[0,1,2,3].map(i=>num3('axis'+i)),auto:val3('mode3')==='1',split:split(),fix:$('#fix32').checked,branch:select.value===''?null:+select.value}
   $('#save3').disabled=true
   const result=await api(url,cfg)
   if(!area.isConnected||token!==rev)return
   if(save){toast('已加入特性曲线');tab=4;render() }else if(result.branches){
    paint()
    branches=result.branches
    branches.forEach((v,i)=>select.add(new Option('分支 '+(i+1)+' · '+v.note.split(' · ').pop()+' · 像素支持 '+Math.round(v.support*100)+'%',i)))
    paint(null,true)
   }else paint(result.curve)
  }catch(e){toast(e.message)}
 }
 $('#try3').onclick=()=>run(false);$('#save3').onclick=()=>run(true)
 if(initial){
  $('#pg3').value=initial.p
  if(initial.axes){
   $('#kind3').value=initial.kind;$('#scale3').value=initial.logs;$('#mode3').value=0
   initial.axes.forEach((v,i)=>$('#axis'+i).value=v)
   $('#note3').value=initial.note
  }
  load(initial)
 }else load()
}
let condition3={bus:40,temp:100,rms:10,gate:0,order:'p',metric:'Coss',prefer:'built'}
function screen3(doc,series,o){
 if(o.prefer==='custom')series=[...series].sort((a,b)=>(b.custom||0)-(a.custom||0))
 const src=Physics.sources(doc,series),rating=src.rating
 const result={name:doc.name,rating,status:'可比较'}
 if(!rating||rating<=o.bus){result.status=rating<0?'负耐压，需单独核对':rating?'达到或超过耐压':'耐压未知';return result}
 const model=src.thermal.find(m=>!o.gate||Number(m.s.note.match(/([\d.]+)\s*V\b/)?.[1])===o.gate)
 if(model){
  result.info=model.label+' · P.'+model.s.p
  try{
   const h=Physics.heat(src,{model:src.thermal.indexOf(model),mode:'fixed',ref:o.temp,rms:o.rms,other:0})
   result.r=h.r;result.p=h.p
   if(o.metric==='RDS(on)'){
    const scale=model.r25/Physics.interp(model.s.points,25)
    result.line=model.s.points.map(([x,y])=>[x,y*scale])
   }
  }catch{result.status='结温或曲线越界'}
 }else result.status='无匹配驱动或基准'
 for(const k of ['Coss','Qoss','Eoss']){
  const curves=series.filter(s=>s.k===k&&s.points[0][0]<=o.bus&&s.points.at(-1)[0]>=o.bus)
  const s=curves.find(s=>!s.base)||curves[0]
  if(!s)continue
  if(s.base>0){if(k==='Qoss')result.partial=s.base;continue}
  result[k]=Physics.interp(s.points,o.bus)
  result[k+'Src']=s.method+' P.'+s.p
  if(k===o.metric)result.line=s.points.filter(([x])=>x<rating)
 }
 return result
}
async function bench(selected){
 const box=$('#bench'),o=condition3
 const metrics=[['Coss','Coss / pF'],['Qoss','Qoss / nC'],['Eoss','Eoss / μJ']]
 box.innerHTML=`<div class="panel lab"><div class="between"><h2>同工况对比 · ${selected.length} 款</h2><button id="all3">全选</button></div>
 <div class="fields">${field3('bus','母线 / V',o.bus)}${field3('temp','结温 / °C',o.temp)}${field3('rms','单管 RMS / A',o.rms)}${field3('gate','VGS / V · 0 随手册',o.gate)}
 ${options3('order','升序排列',[['p','导通损耗'],['r','热态电阻'],...metrics])}${options3('metric','曲线叠加',[...metrics,['RDS(on)','RDS(on) / mΩ']])}${options3('prefer','曲线来源',[['built','内置优先'],['custom','新标定优先']])}<button id="out3">导出 CSV</button></div>
 <div id="matrix3">读取曲线…</div>
 <small>固定结温，优先使用首个匹配的非 Max 曲线。VGS 为 0 时各管驱动可能不同，请核对条件。耐压仅核对母线。缺值与区间增量不参与对应列排序。下图仅绘制覆盖工作点的完整曲线，电阻图横轴为结温 °C，其余为 VDS。</small><div id="lines3"></div></div>`
 $('#prefer').value=o.prefer;$('#order').value=o.order;$('#metric').value=o.metric
 $('#all3').onclick=()=>{chosen=new Set([...document.querySelectorAll('.choices label')].flatMap((a,i)=>a.style.display==='none'?[]:[docs[i].id]));compare()}
 $('#out3').disabled=true
 const sets=await Promise.all(selected.map(x=>api('/curves/'+x.id).catch(()=>null)))
 if(!box.isConnected)return
 function refresh(){
  for(const key of Object.keys(o))o[key]=['order','metric','prefer'].includes(key)?val3(key):num3(key)
  $('#out3').disabled=true;$('#lines3').innerHTML=''
  if(!(o.bus>0&&o.rms>=0&&o.rms<=1e5&&o.gate>=0&&Number.isFinite(o.temp))){$('#matrix3').textContent='请检查工况数值';return}
  const rows=selected.map((x,i)=>sets[i]?screen3(x,sets[i].series,o):{name:x.name,status:'曲线读取失败'})
  rows.sort((a,b)=>(a[o.order]??Infinity)-(b[o.order]??Infinity))
  const header=['型号','VDSS / V','热态 mΩ','导通 W','Coss pF','Qoss nC','Eoss μJ','判定','电阻条件']
  const values=rows.map(r=>[r.name,r.rating,r.r,r.p,r.Coss,r.Qoss,r.Eoss,r.status+(r.partial?' · 缺 0–'+pretty3(r.partial)+' V':''),r.info])
  $('#matrix3').innerHTML='<div class="scroll"><table><thead><tr>'+header.map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+values.map((row,i)=>'<tr>'+row.map((v,j)=>'<td>'+esc(typeof v==='number'?pretty3(v):v??'—')+(j>=4&&j<=6?'<small>'+esc(rows[i][metrics[j-4][0]+'Src'])+'</small>':'')+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
  $('#out3').disabled=!rows.length
  $('#out3').onclick=()=>download3('comparison',[[...header,'Vbus','Tj','Irms','VGS (0=auto)','C来源','Q来源','E来源'],...values.map((v,i)=>[...v,o.bus,o.temp,o.rms,o.gate,...metrics.map(([k])=>rows[i][k+'Src'])])])
  draw3($('#lines3'),rows.filter(r=>r.line?.length).map(r=>[r.name,r.line]),o.metric==='RDS(on)'?o.temp:o.bus,o.metric==='RDS(on)'?'°C':'V')
 }
 box.oninput=refresh;refresh()
}
function draw3(target,lines,marker,unit){
 if(!lines.length){target.textContent='暂无可叠加的曲线';return}
 let l=Infinity,r=-Infinity,b=Infinity,t=-Infinity
 for(const [,points] of lines)for(const [x,y] of points){l=Math.min(l,x);r=Math.max(r,x);b=Math.min(b,y);t=Math.max(t,y)}
 if(b===t){const pad=Math.abs(b)*.1||1;b-=pad;t+=pad}
 const X=x=>78+766*(x-l)/(r-l||1),Y=y=>202-180*(y-b)/(t-b||1)
 let svg='',key=''
 for(let i=0;i<5;i++){
  const x=l+(r-l)*i/4,y=b+(t-b)*i/4
  svg+='<path stroke="#e1eaef" d="M78 '+Y(y)+'H844M'+X(x)+' 22V202"/><text x="70" y="'+(Y(y)+4)+'" text-anchor="end">'+pretty3(y)+'</text><text x="'+X(x)+'" y="223" text-anchor="middle">'+pretty3(x)+' '+unit+'</text>'
 }
 if(marker!=null&&marker>=l&&marker<=r)svg+='<path d="M'+X(marker)+' 22V202" stroke="#c57a30" stroke-dasharray="4 3"/>'
 lines.forEach(([name,points],i)=>{
  const color=['#007d6c','#316ac3','#cb5626','#9a4db5','#af8428','#cc3878','#234455','#669b16'][i%8]
  key+='<b style="color:'+color+'">━ '+esc(name)+'</b>　'
  svg+='<polyline stroke="'+color+'" stroke-width="2" fill="none" points="'+points.map(([x,y])=>X(x)+','+Y(y)).join(' ')+'"/>'
 })
 target.innerHTML='<div class="legend3">'+key+'</div><svg viewBox="0 0 910 240" width="100%" fill="#516779">'+svg+'</svg>'
}
