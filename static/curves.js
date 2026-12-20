'use strict';
const sync=new BroadcastChannel('insight-library')
function forget(id){
 for(const key of ['point-','heat-','zvs-'])localStorage.removeItem(key+id)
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
 const rows=[['device','parameter','method','page','figure','condition','x_unit','y_unit','base_V','x','y']]
 for(const r of series)for(const [x,y] of r.points)rows.push([d.name,curveName(r),r.method,r.p,r.fig,r.note,r.k==='RDS(on)'?'°C':'V',r.unit,r.base??'',x,y])
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(a=>a.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
 link.download=d.name+'-curves.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
async function curveView(){
 const area=$('#view')
 area.innerHTML='<div class="panel empty">正在从本地 PDF 追踪图线…</div>'
 let data
 try{data=await api('/curves/'+d.id)}catch(e){area.textContent=e.message;return}
 if(!area.isConnected)return
 const all=data.series,keys=['RDS(on)','Coss','Qoss','Eoss']
 if(!all.length){area.innerHTML='<div class="panel pad"><h2>此版式尚未校准</h2><p>V1.1 已校准 8 款手册。当前型号或页面不匹配，未生成曲线。仍可查看参数表和原始手册。</p></div>';return}
 area.innerHTML='<div class="panel"><div class="bar"><div id="kinds"></div><button id="csv">↓ 曲线 CSV</button></div><div class="plotBody"><div class="between"><select id="series"></select><button id="jump" class="compact"></button></div><div id="chart"></div><div class="readout"><label id="xname" for="x"></label><input id="x" type="number" step="any"><span>→</span><strong id="answer"></strong></div><p id="warning"></p><details class="proof" open><summary>原图核对与轨迹叠加</summary><div id="overlay"></div></details><div class="notice">使用已校准的图框和坐标轴自动提取。图例遮挡与网格交叉处有插值，建议对照原图。只在已提取范围内读数，曲线不等于保证限值。</div></div></div><p>'+esc(data.errors.join(' · '))+'</p>'
 $('#csv').onclick=()=>csv(all)
 function pick(k){
  $('#kinds').innerHTML=keys.map(z=>'<button data-kind="'+z+'" '+(!all.some(a=>a.k===z)?'disabled':'')+' class="'+(k==z?'primary':'')+'">'+z+'</button>').join('')
  const a=all.filter(r=>r.k===k)
  $('#series').innerHTML=a.map((r,i)=>'<option value="'+i+'">'+curveName(r)+'　'+r.method+' · '+esc(r.note)+'</option>').join('')
  $('#series').onchange=()=>plot(a[+$('#series').value],all.find(x=>x.k==='Coss'))
  plot(a[0],all.find(x=>x.k==='Coss'))
 }
 $('#kinds').onclick=e=>{if(e.target.dataset.kind)pick(e.target.dataset.kind)}
 pick(all[0].k)
}
function relative(x,a,b,log){return log?Math.log(x/a)/Math.log(b/a):(x-a)/(b-a)}
function overlay(r){
 const [l,t,right,b]=r.box,[xmin,xmax,ymin,ymax]=r.axes
 const [w,h]=r.size,src='/doc/'+d.id+'/'+r.p
 const path=r.points.map(([x,y])=>[l+(right-l)*relative(x,xmin,xmax,r.logs.includes('x')),b-(b-t)*relative(y,ymin,ymax,r.logs.includes('y'))].join(',')).join(' ')
 $('#overlay').innerHTML='<svg viewBox="'+[l-40,t-14,right-l+56,b-t+46].join(' ')+'"><defs><clipPath id="crop"><rect x="'+(l-40)+'" y="'+(t-14)+'" width="'+(right-l+56)+'" height="'+(b-t+46)+'"/></clipPath></defs><image clip-path="url(#crop)" href="'+src+'" width="'+w+'" height="'+h+'"/><polyline fill="none" stroke="#e35320" opacity=".8" stroke-width="1.35" points="'+path+'"/></svg><div><h2>图 '+r.fig+' · '+r.k+'</h2><p>'+esc(r.note)+'</p><label><input type="checkbox" checked id="trace"> 叠加提取线</label><p>横轴'+(r.logs.includes('x')?'对数':'线性')+' · 纵轴'+(r.logs.includes('y')?'对数':'线性')+'</p></div>'
 $('#trace').onchange=e=>$('#overlay polyline').style.visibility=e.target.checked?'visible':'hidden'
}
function plot(r,currentCap){
 const a=r.points,lo=a[0][0],hi=a.at(-1)[0],ys=a.map(p=>p[1]),min=Math.min(...ys),max=Math.max(...ys)
 const deg=r.k==='RDS(on)',xunit=deg?'°C':'V',xu=deg?'Tj / °C':'VDS / V'
 const logX=r.logs.includes('x'),logY=r.logs.includes('y')
 const xx=v=>76+752*relative(v,lo,hi,logX),yy=v=>259-223*relative(v,min,max,logY)
 const tick=(l,h,n,log)=>log?l*(h/l)**n:l+(h-l)*n
 let grid=''
 for(let i=0;i<6;i++){
  const x=tick(lo,hi,i/5,logX),y=tick(min,max,i/5,logY)
  grid+='<path d="M76 '+yy(y)+'H828M'+xx(x)+' 36V259" stroke="#dfebef"/><text x="66" y="'+(yy(y)+5)+'" text-anchor="end">'+(+y.toPrecision(4))+'</text><text x="'+xx(x)+'" y="280" text-anchor="middle">'+(+x.toPrecision(4))+'</text>'
 }
 $('#chart').innerHTML='<svg viewBox="0 0 880 312" role="img" aria-label="'+r.k+' 特性曲线"><text x="76" y="20">'+curveName(r)+' / '+r.unit+'</text>'+grid+'<polyline points="'+a.map(([x,y])=>xx(x)+','+yy(y)).join(' ')+'" stroke="#007d6c" stroke-width="2.8" fill="none"/><text x="450" y="307" text-anchor="middle">'+xu+'</text><g id="cross"><path fill="none" stroke="#397986" stroke-dasharray="4 3"/><circle fill="#007d6c" stroke="white" stroke-width="2" r="6"/></g></svg>'
 $('#jump').textContent='P. '+r.p+' · 图 '+r.fig+' ↗'
 $('#jump').onclick=()=>{page=r.p;tab=2;render()}
 $('#xname').textContent=xu
 const input=$('#x')
 input.min=lo;input.max=hi
 const fromC=r.base!=null
 $('#warning').textContent=(fromC?(r.base>0?'仅显示 '+fmt(r.base)+' V 起的区间增量，低压段未计入，不能当作总量。':'从 0 V 起按 Coss 分段线性积分估算。')+(r.k==='Qoss'?' ΔQ = ∫ Coss dV。':' ΔE = ∫ V Coss dV。')+' 下方核对积分所用的 Coss。':(r.unit==='×'?'相对于 25 °C 的归一化倍数，不是 mΩ。':'直接读取厂家曲线。'))+'  范围 '+fmt(lo)+' – '+fmt(hi)+' '+xunit+'，共 '+a.length+' 点。'
 overlay(fromC?currentCap:r)
 function read(){
  const v=input.valueAsNumber,ok=v>=lo&&v<=hi
  $('#cross').style.display=ok?'':'none'
  if(!ok){$('#answer').textContent='超出曲线范围';return}
  let j=1;while(j<a.length-1&&a[j][0]<v)j++
  const [x0,y0]=a[j-1],[x1,y1]=a[j],q=y0+(y1-y0)*(v-x0)/(x1-x0)
  $('#answer').textContent=curveName(r)+' ≈ '+(+q.toPrecision(4))+' '+r.unit
  $('#cross path').setAttribute('d','M76 '+yy(q)+'H'+xx(v)+'V259')
  $('#cross circle').setAttribute('cx',xx(v));$('#cross circle').setAttribute('cy',yy(q))
 }
 input.oninput=read;input.value=deg?25:Math.round((hi+lo)/2);read()
 const svg=$('#chart svg')
 svg.onpointermove=svg.onclick=e=>{
  const u=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse()).x
  if(u>=76&&u<=828){input.value=fmt(tick(lo,hi,(u-76)/752,logX));read()}
 }
}

