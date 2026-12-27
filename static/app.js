'use strict';
const $=q=>document.querySelector(q),esc=s=>String(s??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))
let docs=[],d,tab=0,filter='',query='',page=1,timer,chosen=new Set()
const el=$('#content'),modal=$('#detail'),names=['Min','Typ','Max']
const groups=['静态特性','驱动与电荷','动态特性','反向导通','额定与热']
function toast(s){clearTimeout(timer);$('#toast').textContent=s;$('#toast').hidden=false;timer=setTimeout(()=>$('#toast').hidden=true,4500)}
async function api(url,body){
 const json=body&&!(body instanceof FormData)
 let r
 try{r=await fetch(url,body?{method:'POST',headers:{'X-Insight':'1',...(json?{'Content-Type':'application/json'}:{})},body:json?JSON.stringify(body):body}:{})
 }catch{throw Error('本地服务连接中断。请重新启动 V3.12，保留当前页面后重试。')}
 const a=await r.json().catch(()=>{throw Error(r.status===413?'文件过大，限制为 40 MB':'服务返回异常（'+r.status+'），请检查启动窗口后重试')})
 if(!r.ok)throw Error(a.error||(r.status==413?'文件过大，限制为 40 MB':'请求失败，请检查本地服务和输入'))
 return a
}
if(['8310','8315','8321'].includes(location.port)){
 const link=document.createElement('a')
 link.href='http://127.0.0.1:8312/'
 link.textContent='点击打开新版 V3.12 · SiC 图页定位与曲线核对'
 link.className='panel pad'
 el.before(link)
}
function list(){
 const q=$('#search').value.toLowerCase()
 $('#count').textContent=docs.length
 $('nav').innerHTML=docs.map((o,i)=>(o.name+' '+(o.variants||[]).join(' ')+' '+o.brand+' '+o.tech).toLowerCase().includes(q)?'<div class="device"><button data-idx="'+i+'" class="'+(o==d?'active':'')+'"><span class="chip '+(o.tech=='SiC'?'sic':'')+'">'+esc(o.tech)+'</span><span>'+esc(o.name)+'<small>'+esc(o.pkg)+' · '+(o.items.find(r=>r.k=='VDSS')?.vals[0]??'—')+' V</small></span></button><button class="remove" data-remove="'+i+'" title="删除 '+esc(o.name)+' 并清理缓存" aria-label="删除 '+esc(o.name)+'"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" width="17"><path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/></svg></button></div>':'').join('')||'<p>没有匹配器件</p>'
}
function select(o){d=o;tab=0;filter=query='';page=1;render();window.scrollTo(0,0)}
$('nav').onclick=e=>{let b=e.target.closest('button');if(b?.dataset.remove!=null)confirmRemove(docs[b.dataset.remove]);else if(b)select(docs[b.dataset.idx])}
$('#search').oninput=list
$('#up').onclick=()=>$('#file').click()
$('#file').onchange=e=>upload([...e.target.files])
document.ondragover=e=>{e.preventDefault();if(!modal.open)$('#drop').hidden=false}
document.ondragleave=e=>{if(!e.relatedTarget)$('#drop').hidden=true}
document.ondrop=e=>{e.preventDefault();$('#drop').hidden=true;if(!modal.open)upload([...e.dataTransfer.files])}
let reading310=false
async function upload(fs){
 if(reading310)return toast('请等待当前批次完成后再选择文件')
 if(!fs.length)return
 reading310=true
 $('#file').disabled=true
 try{
 let last,log=[]
 for(const f of fs){
  $('#up').textContent='正在解析 '+(log.length+1)+' / '+fs.length
  try{const b=new FormData();b.append('file',f);const r=await api('/api',b);last=r.device;log.push(last.name+(r.duplicate?' 已存在，保留修订':' 已导入'))}catch(e){log.push(f.name+' '+e.message)}
 }
 $('#up').textContent='＋　上传数据手册';$('#file').value=''
 if(last){docs=await api('/api');$('#search').value='';select(docs.find(o=>o.id==last.id))}
 if(log.length)toast(log.join(' ｜ '))
 if(log.some(s=>!s.endsWith(' 已导入')&&!s.endsWith(' 已存在，保留修订'))){
  el.insertAdjacentHTML('afterbegin','<div class="ux310"><span>'+esc(log.join(' ｜ '))+'。请检查文件是否损坏或加密，支持 1–150 页、单份不超过 40 MB。</span><button id="retryUp310">重新选择</button></div>')
  $('#retryUp310').onclick=()=>$('#file').click()
 }
 }catch(e){toast(e.message)}
 finally{reading310=false;$('#file').disabled=false;$('#file').value='';$('#up').textContent='＋　上传数据手册'}
}
const art='<svg viewBox="0 0 230 130" aria-hidden="true"><defs><pattern id="grid" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#bdd5d8"/></pattern></defs><rect width="230" height="130" fill="url(#grid)"/><g stroke="#318478" stroke-width="1.6" fill="none"><path d="M22 64h70m-19-24v48m15-54v17m0 6v14m0 6v17m4-52h37V15m-37 70h37v31M92 64h37v21m-29-21 10-5v10zM129 28h36v68h-36m-12-11h24m14-25h20m-10 0-9 13h18z"/><g fill="#f4f7fa"><circle cx="22" cy="64" r="4"/><circle cx="129" cy="15" r="4"/><circle cx="129" cy="116" r="4"/></g></g><g font-family="Consolas" font-size="12" fill="#31766b"><text x="138" y="18">D</text><text x="138" y="120">S</text><text x="18" y="52">G</text></g></svg>'
function render(){
 list();$('#crumb').textContent=tab===3?'器件对比':d?.name||'导入'
 $('.actions').hidden=!d;$('#exports').innerHTML='';$('details').open=false
 if(tab===8){$('#crumb').textContent='波形分析';waveView();return}
 if(!d){el.innerHTML='<div class="empty panel"><h1>导入第一份手册</h1><p>拖放 MOSFET 手册 PDF 至此，单份最多 40 MB。无文字层可手动标定。</p><button data-tab="8">导入仿真波形</button></div>';return}
 $('#exports').innerHTML=['html','xlsx','json'].map(f=>'<a href="/export/'+d.id+'/'+f+'">'+({html:'HTML 报告',xlsx:'Excel 表格',json:'JSON 数据'})[f]+'</a>').join('')
 if(tab===3){compare();return}
 el.innerHTML='<div class="hero">'+art+'<span class="badge">'+esc(d.tech)+' MOSFET</span>　<span class="muted">'+esc(d.brand)+'</span><h1>'+esc(d.name)+'</h1><p>'+esc(d.pkg)+'　 ·　Rev '+esc(d.rev)+'　 ·　'+d.pages+' 页　 ·　'+d.items.length+' 条记录</p></div><div class="metrics">'+['VDSS','RDS(on)','Qg','TJ'].map((k,j)=>{
 let a=d.items.filter(x=>x.k===k),r=(j==1?a.find(x=>x.vals[2]!=null):null)||a[0],n=j==0?0:j==3?2:r?.vals[1]!=null?1:2
 return '<button data-row="'+d.items.indexOf(r)+'" '+(r?'':'disabled')+'><span>'+['漏源耐压','导通电阻','栅极电荷','最高结温'][j]+' · '+k+'</span><strong>'+(r?.conflict&&!r.original?'待核对':r?.vals[n]??'—')+'</strong> <b>'+esc(r?.u)+'</b><small>'+names[n]+' · '+(a.length>1?a.length+' 组条件 · ':'')+(r?'第 '+r.p+' 页':'未提取')+'</small></button>'
 }).join('')+'<button id="idm310" disabled>脉冲电流读取中</button><button id="id310" disabled>连续电流读取中</button></div><div class="tabs">'+['参数明细','图表工作台','特性曲线','曲线标定','SOA 过流','工况计算','热设计','ZVS 分析','非线性换流','电热仿真','原始手册'].map((t,j)=>{const i=[0,12,4,7,11,1,5,6,9,10,2][j];return '<button data-tab="'+i+'" class="'+(tab==i?'chosen':'')+'">'+t+'</button>'}).join('')+'</div><div id="view"></div>'
 loadRatings310(d)
 if(tab===7){const init=window.pending31;window.pending31=null;studioView(init)}if(d.items.some(r=>r.conflict&&!r.original))$('#view').insertAdjacentHTML('beforebegin','<div class="notice bad">首页与内页电阻单位冲突，该参数已停用。请先核对并修订。</div>')
 if(d.variants?.length>1)$('#view').insertAdjacentHTML('beforebegin','<div class="notice">同一手册包含多个型号或订货代码，请核对封装与适用条件。'+d.variants.map(esc).join(' · ')+'</div>')
 if(tab===12)charts312();if(tab===11)soaView311();if(tab===10)electro36();if(tab===9)switchView34();if(tab===0)table();if(tab===1)calc();if(tab===2)source();if(tab===4)curveView();if(tab===5||tab===6)engineering(tab===5)
}
function table(){
 $('#view').innerHTML='<div class="panel"><div class="bar"><h2>电气与热参数　<small id="total"></small></h2><div class="actions"><input id="q" placeholder="查找参数或条件" type="search"><select id="group"><option value="">全部分类</option>'+groups.map(g=>'<option>'+g+'</option>').join('')+'</select></div></div><div class="scroll"><table><thead><tr><th>参数 / 名称</th><th align="right">Min</th><th align="right">Typ</th><th align="right">Max</th><th>单位</th><th>测试条件摘录</th><th>原文 ↗</th></tr></thead><tbody></tbody></table></div></div><div class="notice">点击记录核对原页或修订。横线表示未列出或未提取。条件可能省略共享单元格、上下标及脚注，请以原表为准。</div>'
 actions310()
 $('#q').value=query;$('#group').value=filter
 $('#q').oninput=$('#group').onchange=()=>{
  query=$('#q').value;filter=$('#group').value
  let a=d.items.filter(r=>(!filter||r.group==filter)&&(r.k+r.label+r.c).toLowerCase().includes(query.toLowerCase())).sort((a,b)=>groups.indexOf(a.group)-groups.indexOf(b.group))
  $('#total').textContent=a.length+' 条'
  $('tbody').innerHTML=a.map(r=>'<tr tabindex="0" class="click" data-row="'+d.items.indexOf(r)+'" '+(r?'':'disabled')+'><td>'+grade35(d.grades?.[d.items.indexOf(r)]?.grade)+r.k+'<small>'+r.label+(r.method?' · '+esc(r.method):'')+(r.original?' · 已修订':'')+'</small></td>'+r.vals.map(v=>'<td class="num">'+(v??'—')+'</td>').join('')+'<td>'+r.u+'</td><td class="condition '+(r.c.includes('注意：')?'bad':'')+'">'+esc(r.c||'—')+'</td><td class="page">P. '+r.p+' ↗</td></tr>').join('')||'<tr><td class="empty" colspan="7">没有匹配的记录</td></tr>'
 }
 $('#q').oninput();evidence35()
}
function show(i){
 let r=d.items[i];if(r&&!r.box)r={...r,box:[2,98]};if(r?.manual)return entry310(i);if(!r)return toast('未提取此参数')
 page=r.p
 modal.innerHTML='<div class="bar"><h2>'+esc(d.name)+'　·　第 '+page+' 页</h2><div class="actions"><button id="zoom">放大</button><button id="close">关闭 ×</button></div></div><div class="split"><div class="preview"><div class="sheet"><img alt="原始手册页面"><div class="mark" style="top:'+r.box[0]+'%;height:'+(r.box[1]-r.box[0])+'%"></div></div></div><form class="pad"><h2>'+r.k+' · '+r.u+'</h2><p>'+r.label+' / '+(r.original?'已修订':r.method||'自动提取')+'</p><div class="row">'+names.map((n,j)=>'<label>'+n+'<input type="number" step="any" value="'+(r.vals[j]??'')+'"></label>').join('')+'</div><label>测试条件<textarea rows="5" maxlength="2000">'+esc(r.c)+'</textarea></label><p>高亮区定位到参数行。多组条件可能共用同一区域，保存前请核对列序与脚注。</p><button class="primary">保存修订</button> '+(r.original?'<button type="button" id="reset">恢复自动值</button>':'')+'<div class="bad" id="err"></div></form></div>'
 review35($('#detail form'),d.grades?.[i],d.id)
 modal.showModal();$('#close').onclick=()=>modal.close()
 const focus=()=>{$('.preview').scrollTop=$('.mark').getBoundingClientRect().top-$('.preview').getBoundingClientRect().top+$('.preview').scrollTop-$('.preview').clientHeight*.37}
 $('.sheet img').onload=focus;$('.sheet img').src='/doc/'+d.id+'/'+page
 $('#zoom').onclick=()=>{let z=$('.sheet');z.style.width=z.style.width?'':'155%';focus()}
 async function save(restore){
 try{
 const data=await api('/api/'+d.id+'/'+i,{version:d.version,restore,vals:[...modal.querySelectorAll('input')].map(a=>a.value===''?null:+a.value),c:$('#detail textarea').value})
 docs[docs.indexOf(d)]=data;d=data;modal.close();render();toast('已保存到本地器件库')
 }catch(e){$('#err').textContent=e.message}}
 $('#detail form').onsubmit=e=>{e.preventDefault();save(false)}
 if($('#reset'))$('#reset').onclick=()=>save(true)
}
function source(){
 $('#view').innerHTML='<div class="panel source"><div class="bar"><div class="actions"><button id="prev">上一页</button><select id="pages">'+Array.from({length:d.pages},(_,i)=>'<option>'+(i+1)+'</option>').join('')+'</select><button id="next">下一页</button></div><a href="/doc/'+d.id+'/0">↓ 原始 PDF</a></div><img src="/doc/'+d.id+'/'+page+'" alt="手册第 '+page+' 页"></div>'
 $('#view .source .actions').insertAdjacentHTML('beforeend','<button id="markPage310">标定本页曲线</button><button id="addPage310">补录本页参数</button>')
 $('#markPage310').onclick=()=>{window.pending31={p:page};tab=7;render()}
 $('#addPage310').onclick=()=>entry310()
 $('#pages').value=page;$('#pages').onchange=e=>{page=+e.target.value;source()};$('#prev').onclick=()=>{if(page>1){page--;source()}};$('#next').onclick=()=>{if(page<d.pages){page++;source()}}
}
function calc(){
 const store='point-'+d.id,old=JSON.parse(localStorage.getItem(store)||'{}')
 function opts(k,id){
 return '<label class="wide">'+k+' 数据来源<select id="'+id+'">'+d.items.flatMap((r,i)=>r.k===k&&(!r.conflict||r.original)?r.vals.map((v,j)=>v==null?'':'<option value="'+i+'-'+j+'">'+names[j]+' · '+v+' '+r.u+'　'+esc(r.c)+'　P.'+r.p+'</option>'):[]).join('')+'</select></label>'
 }
 $('#view').innerHTML='<div class="panel pad"><h2>单管工况估算</h2><p>以你选定的手册值估算，输入自动保存在当前浏览器。请核对栅压、温度和测试电流。</p><div class="inputs">'+[['peak','含尖峰 VDS 峰值 / V'],['util35','耐压利用率上限 / %（留空 100）'],['rms','整周期沟道 RMS 电流 / A'],['freq','每秒开关周期数 / kHz'],['swing','栅压摆幅 ΔVGS / V']].map(([id,t])=>'<label>'+t+'<input id="'+id+'" type="number" min="0" step="any" placeholder="待输入"></label>').join('')+opts('RDS(on)','res')+opts('Qg','charge')+'</div><div class="result"></div><small>电压裕量 = VDSS(min) × 利用率上限 − Vpeak　 ·　Pcond = Irms² RDS(on)　 ·　Pgate ≈ Qg ΔVGS f<br>请使用与摆幅相符的 Qg。未计温升、开关与二极管损耗。本页只核对峰值与降额限制，未校验栅压绝对值、SOA 和温升。</small></div>'
 const inputs=[...document.querySelectorAll('.inputs input,.inputs select')]
 function update(){
 const a=Object.fromEntries(inputs.map(x=>[x.id,x.value]));localStorage.setItem(store,JSON.stringify(a))
 const val=id=>{let [i,j]=a[id].split('-');return d.items[i]?.vals[j]??NaN}
 let v=d.items.find(x=>x.k=='VDSS')?.vals[0]
 let nums=['peak','rms','freq','swing'].map(id=>a[id]!==''&&+a[id]>=0?+a[id]:NaN)
 const [peak,rms,f,s]=nums
 const utilization=a.util35===''?100:Number(a.util35)
 if(!(utilization>0&&utilization<=100&&v>0&&Number.isFinite(peak))||peak>=v*utilization/100){$('.result').textContent='请填写含尖峰峰值，检查额定耐压及降额限制，已停止估算';return}
 $('.result').innerHTML=[v*utilization/100-peak,rms*rms*val('res')/1000,val('charge')*s*f/1e6].map((x,i)=>'<div>'+['耐压裕量 / V','导通损耗 / W','驱动功耗 / W'][i]+'<strong class="'+(i===0&&x<=0?'bad':'')+'">'+(Number.isFinite(x)?+x.toPrecision(6):'—')+'</strong></div>').join('')
 }
 const mainR=d.items.findIndex(r=>r.k==='RDS(on)'&&(!r.conflict||r.original)&&r.vals[2]!=null&&r.vals[1]!=null)
 if(mainR>=0)$('#res').value=mainR+'-1'
 for(const x of inputs){if(old[x.id]!=null)x.value=old[x.id];x.oninput=update}update()
}
function compare(){
 const a=docs.filter(x=>chosen.has(x.id)),ks=[...new Set(a.flatMap(x=>x.items.map(r=>r.k)))]
 el.innerHTML='<div class="between"><h2>器件对比</h2><button data-tab="0">返回参数</button></div><p>勾选器件，按测试条件逐项对照。下方保留原始参数和测试条件。</p><div class="choices">'+docs.map((x,i)=>'<label><input type="checkbox" value="'+i+'" '+(a.includes(x)?'checked':'')+'> '+esc(x.name)+'</label>').join('')+'</div><div class="panel scroll"><table class="compare"><thead><tr><th>参数</th>'+a.map(x=>'<th>'+esc(x.name)+' · '+esc(x.pkg)+'</th>').join('')+'</tr></thead><tbody>'+ks.map(k=>'<tr><td>'+k+'</td>'+a.map(x=>'<td>'+(x.items.filter(r=>r.k===k).map(r=>'<div class="click" data-device="'+docs.indexOf(x)+'" data-row="'+x.items.indexOf(r)+'">'+r.vals.map((v,j)=>v==null?'':names[j]+' '+v).filter(Boolean).join(' / ')+' '+r.u+'<small>'+esc(r.c)+' · P.'+r.p+'</small></div>').join('')||'—')+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
 $('.choices').insertAdjacentHTML('afterend','<section id="bench"></section>');bench(a)
 $('.choices').insertAdjacentHTML('beforebegin','<div class="between"><input type="search" id="filter31" placeholder="查找型号或厂商"><button id="clear31">清空勾选</button></div>')
 $('#clear31').onclick=()=>{chosen.clear();compare()}
 $('#filter31').oninput=e=>{
  const q=e.target.value.trim().toLowerCase()
  document.querySelectorAll('.choices label').forEach((label,i)=>label.style.display=(docs[i].name+' '+docs[i].brand).toLowerCase().includes(q)?'':'none')
 }
 $('.choices').onchange=e=>{chosen[e.target.checked?'add':'delete'](docs[e.target.value].id);compare()}
}
$('#compare').onclick=()=>{tab=3;chosen.add(d.id);if(chosen.size===1){const other=docs.find(x=>x!=d&&x.tech===d.tech)||docs.find(x=>x!=d);if(other)chosen.add(other.id)}render()}
el.onclick=e=>{const x=e.target.closest('[data-tab],[data-row]');if(!x)return
 if(x.dataset.tab!=null){tab=+x.dataset.tab;render()}
 else {if(x.dataset.device!=null){d=docs[x.dataset.device];render()}show(+x.dataset.row)}}
el.onkeydown=e=>{if(e.key==='Enter'&&e.target.matches('tr'))e.target.click()}
document.onclick=e=>{if(!e.target.closest('summary'))$('details').open=false}
async function openLibrary310(){
 try{
  const a=await api('/api')
  docs=a
  const params=new URLSearchParams(location.search)
  const target=a.find(q=>q.id===params.get('device')||q.name===params.get('device'))
  if(target&&params.has('figure')){
   d=target;tab=12;window.jump312={fig:params.get('figure')};render()
  }else select(target||a[0])
 }catch(e){
  el.innerHTML='<div class="panel pad"><h2>暂时无法打开器件库</h2><p>'+esc(e.message)+'</p><button class="primary" id="retryLibrary310">重新读取器件库</button></div>'
  $('#retryLibrary310').onclick=openLibrary310
 }
}
openLibrary310()

const ratingCache310=new Map()
let bundled310
async function getRatings310(doc){
 const response=await fetch('/ratings310/'+doc.id)
 if(response.ok)return response.json()
 if(response.status!==404)throw Error('电流读取失败')
 // An existing V3.12 service may still have the earlier route table.
 bundled310??=api('/static/ratings-sample310.json')
 const result=structuredClone((await bundled310)[doc.id]||{IDM:[],ID:[]})
 for(const k of ['IDM','ID']){
  const old=doc.items.filter(q=>q.k===k&&q.vals[2]!=null)
  for(const q of old)if(q.original||!result[k].length)result[k].unshift({value:q.vals[2],p:q.p,text:q.c,condition:q.original?'人工修订':'原表记录'})
 }
 return result
}
async function loadRatings310(doc){
 const group=$('.metrics'),key=doc.id+'-'+doc.version
 if(!group)return
 try{
  if(!ratingCache310.has(key))ratingCache310.set(key,getRatings310(doc))
  const result=await ratingCache310.get(key)
  if(!group.isConnected)return
  for(const k of ['IDM','ID']){
   const btn=group.querySelector('#'+k.toLowerCase()+'310'),pulse=k==='IDM'
   const title=pulse?'脉冲漏极电流':'连续漏极电流'
   const list=result[k],v=list[0],values=v?.multi?[...new Set(list.filter(q=>q.multi&&q.p===v.p&&q.text===v.text).map(q=>q.value))]:[v?.value]
   const label=v?.multi?'多封装 · 核对型号':v?.condition==='limited by Tjmax'?'脉宽受最高结温限制':v?.condition
   const short=label?.replace(/pulse duration/i,'脉宽').replace(/duty cycle/i,'占空比')
   btn.innerHTML='<span>'+title+' · '+k+'</span><strong>'+(v?values.join(' / '):'—')+'</strong> <b>'+(v?'A':'')+'</b><small>'+esc(short||'未识别')+'</small>'
   btn.title=(short||'未识别')+' · 点击查看原表与限制'
   if(!v){btn.disabled=false;btn.onclick=()=>entry310(null,false,k);continue}
   btn.disabled=false
   btn.onclick=()=>{
    modal.innerHTML='<div class="bar"><h2>'+esc(doc.name)+' · '+title+' '+k+'</h2><button id="closeRating">关闭 ×</button></div><div class="pad"><p class="notice">'+(pulse?'脉冲额定值仅在指定条件下适用。结合实际 VDS、脉宽、占空比、初始结温和安全工作区 SOA 核对，不可直接作为短路保护阈值。':'连续电流取决于散热、温度和栅压。封装、电气和热限制须同时满足，TC 为壳温，TA 为环境温度。')+'</p>'+list.map((q,i)=>'<div class="ratingRow310"><strong>'+q.value+' A</strong>　'+esc(q.multi?'多封装 · 核对列序':q.condition)+'　<button data-rating="'+i+'">原表第 '+q.p+' 页 ↗</button><p>'+esc(q.text)+'</p></div>').join('')+'<p>自动识别候选，原文可能跨行。使用前请核对完整表格和脚注。</p></div>'
    $('#closeRating').onclick=()=>modal.close()
    modal.querySelectorAll('[data-rating]').forEach(x=>x.onclick=()=>{page=list[+x.dataset.rating].p;modal.close();tab=2;render()})
    modal.showModal()
   }
  }
 }catch(err){
  ratingCache310.delete(key)
  for(const btn of group.querySelectorAll('#idm310,#id310'))btn.textContent='电流未识别 · 请核对原表'
 }
}

