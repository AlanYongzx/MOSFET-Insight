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
const isExtra310=()=>['ID–VDS|A','ID–VGS|A','Custom|custom'].includes(val3('kind3'))
const fields310={title:'曲线名称',xname:'X 名称',xunit:'X 单位',yname:'Y 名称',unit:'Y 单位'}
async function studioView(initial){
 const area=$('#view'),id=d.id
 area.innerHTML='<div class="panel lab">读取图页…</div>'
 const url='/studio/'+id
 let data
 try{data=await api('/manual310/'+id)}catch{
  try{data=await api('/curves/'+id)}catch{data={custom:[],series:[],suggestions:[],extra310:[],offline:true}}
 }
 if(!data||!area.isConnected)return
 const saved=data.custom||[]
 const guides=[]
 if(d.tech==='SiC'&&!initial&&!window.reopen310){
  area.innerHTML='<div class="panel lab">正在定位原图与图题… <button id="skipGuide">直接手动选页</button></div>'
  const skip=new Promise(resolve=>$('#skipGuide').onclick=()=>resolve(null))
  const auto=await Promise.race([api('/curves/'+id).catch(()=>null),skip])
  if(!area.isConnected)return
  const add=(p,k,s)=>{
   if(!Number.isInteger(p)||p<1||p>d.pages||guides.some(q=>q.p===p&&q.k===k))return
   if(['Coss','Eoss','Qoss','RDS(on)'].includes(k))guides.push({p,k,s})
  }
  for(const s of [...(auto?.suggestions||[]),...(auto?.series||[])])if(!s.custom&&s.base==null)add(s.p,s.k,s)
  for(const [p,keys] of auto?.pages||[])if(p>1||d.pages===1)for(const k of keys)add(p,k)
  guides.sort((a,b)=>Number(!!b.s)-Number(!!a.s)||Number(b.k==='Coss')-Number(a.k==='Coss')||a.p-b.p)
 }

 area.innerHTML=`<div class="panel lab">
 <div class="between"><h2>曲线标定</h2><button data-tab="4">查看曲线与导出 ↗</button></div>
 <div class="fields">${options3('saved3','本地标定',[['','新建曲线'],...saved.map(({n,cfg})=>[n,'P.'+cfg.p+' '+(cfg.labels?.title||cfg.kind)+' '+cfg.note])])}
 <button id="del3">删除标定</button>${field3('pg3','页码 / '+d.pages,data.series[0]?.p||1)}
 ${options3('kind3','参数 / 单位',['RDS(on)|×','RDS(on)|mΩ','Coss|pF','Qoss|nC','Eoss|μJ','ZJC|×','ZJC|K/W','ZJA|×','ZJA|K/W','ID–VDS|A','ID–VGS|A','Custom|custom'].map(s=>[s,s==='Custom|custom'?'自定义曲线':s.replace('|',' · ')]))}
 ${field3('note3','测试条件','','text')}</div>
 <div class="fields">${['X 起点','X 终点','Y 起点','Y 终点'].map((s,i)=>field3('axis'+i,s,[-50,175,0,2][i])).join('')}
 ${options3('scale3','坐标类型',[['','均为线性'],['x','X 对数'],['y','Y 对数'],['xy','双对数']])}
 ${options3('mode3','取点方式',[[1,'自动追踪'],[2,'框选多曲线'],[0,'手动取点']])}</div>
 <div class="tools3"><button id="find38">自动识别本页图框</button><select id="box38"><option>选择图框</option></select><span id="msg38">核对量纲和刻度。ZJC / ZJA 仅选择单脉冲分支，横轴使用秒。</span></div>
 <section id="info39" hidden style="background:#edf7f6;padding:14px;border-radius:12px;margin:12px 0"></section>
 <div id="split32"   hidden><label><input id="fix32" type="checkbox" checked> 修正短缺口和局部尖峰</label> <select id="branch32"></select><p>填写坐标与刻度，点图框左下、右上后预览。从上到下按中位高度编号，请按图例核对橙线，交叉处可能串线。</p></div>
 ${work310()}
 <p id="normal32">核对图框左下角、右上角及坐标范围，锁定图框后再添加曲线点。交叉或陡峭处可补点。预览橙线核对后另存，Coss 同步生成积分曲线。</p></div>`
 const canvas=$('#paper3'),ctx=canvas.getContext('2d')
 let img,xy=[],rev=0,branches=[],shown=null
 $('#precision310 .top310').insertAdjacentHTML('afterend','<div id="customFields310" hidden>'+Object.entries(fields310).map(([k,v])=>field3(k+'310',v,'','text')).join('')+'</div>')
 function labels310(){return Object.fromEntries(Object.keys(fields310).map(k=>[k,val3(k+'310')]))}
 function fillLabels310(c){for(const k in fields310)$('#'+k+'310').value=c?.labels?.[k]||''}
 const split=()=>val3('mode3')==='2',select=$('#branch32')
 select.onchange=()=>paint(branches[select.value],true)
 function paint(curve,preview=false){
  if(!area.isConnected)return
  shown=curve
  $('#customFields310').hidden=val3('kind3')!=='Custom|custom'
  $('#split32').hidden=!split()
  $('#normal32').hidden=split()
  if(!preview){branches=[];select.innerHTML='<option value="">预览后选择分支</option>'}
  $('#save3').disabled=(split()&&!preview)||!curve||!!curve?.method?.startsWith('自动识别')
  const csvOnly=!isExtra310()&&meta?.csvOnly&&!$('#override39')?.checked
  $('#save3').textContent=csvOnly?'导出分支 CSV':'另存曲线'
  $('#step3').textContent=curve?.method?.startsWith('自动识别')?'请先预览并核对，再另存':curve?'已提取 '+curve.points.length+' 点，请核对橙线':['① 点图框左下角','② 点图框右上角','③ 点曲线起点','④ 点曲线终点'][xy.length]||'补充锚点或预览'
  if(split()&&xy.length>=2)$('#step3').textContent=curve?'请核对橙线 · 检出 '+curve.changes.length+' 个可疑点':branches.length?'请选择分支并核对':'点击预览分离曲线'
  if(!split()&&!curve&&xy.length>=2&&!tool.locked())$('#step3').textContent='核对图框及坐标范围'
  tool.quality();tool.draw()
 }
 const tool=precision310(canvas,id,()=>img,()=>xy,v=>{xy=v},split,()=>{rev++;paint();draft()},()=>shown?[shown]:branches)
 $('#precision310').insertBefore($('#split32'),$('.body310'))
 function load(c){
  const page=num3('pg3')
  pager.update(page)
  edited=false;keepDraft=false
  const existing=readDraft(page)
  $('#restoreDraft310').hidden=$('#discard310').hidden=!existing
  draftStatus.textContent=existing?'本页有草稿 · P.'+page:''
  previousMode=val3('mode3');meta=null;$('#info39').hidden=true;rev++;xy=c?.xy?structuredClone(c.xy):[];fillLabels310(c)
  $('#try3').disabled=true
  img=new Image();delete canvas.dataset.loaded;tool.reset()
  img.onload=e=>{if(!area.isConnected||e.target!==img)return;if(!$('#retryPage310').hidden){$('#retryPage310').hidden=true;hint('原图已恢复，可以继续标定。')}canvas.dataset.loaded=String(page);$('#try3').disabled=false;tool.reset(c?.refs310,c?.locked);paint(c?.source||c&&[...data.series,...data.extra310].find(s=>s.custom===+val3('saved3')))}
  $('#retryPage310').hidden=true
  img.onerror=e=>{if(area.isConnected&&e.target===img){$('#retryPage310').hidden=false;hint('原图加载失败。请核对页码，或检查本地手册文件后重试。',true)}}
  img.src='/doc/'+id+'/'+num3('pg3');paint()
 }
 let previousMode=val3("mode3")
 area.oninput=e=>{if(e.target.closest(".pages312"))return;if(!['saved3','branch32'].includes(e.target.id)){if(e.target.id==='mode3'&&split()&&xy.length>2){if(!confirm('框选多曲线会清除现有锚点，继续？')){$('#mode3').value=previousMode;return}xy=xy.slice(0,2)}
  if(e.target.id==='kind3'&&!meta&&!tool.locked()&&isExtra310()&&[0,1,2,3].map(i=>val3('axis'+i)).join(',')==='-50,175,0,2'){
   for(let i=0;i<4;i++)$('#axis'+i).value=''
   toast('请按原图填写横纵轴范围')
  }
  previousMode=val3('mode3');rev++;paint();tool.refresh()}}
 const boxes=$('#box38'),msg=$('#msg38')
 let found=[],meta=null
 $('#precision310 .top310').insertAdjacentHTML('afterend','<div class="ux310 recovery310"><button id="manualMode310">改用手动取点</button><button id="newFrame310">重新框选</button><span id="uxHint310" role="status">可自动识别，也可直接从原图手动取点。</span><button id="retryPage310" hidden>重试加载</button><small id="draftStatus310"></small><button id="restoreDraft310" hidden>恢复草稿</button><button id="discard310" hidden>清除草稿</button></div>')
 const draftKey=draftKey310(id),feedback=$('#uxHint310')
 const draftStatus=$('#draftStatus310')
 let edited=false,restoring=false,keepDraft=false
 function hint(message,error=false){
  feedback.textContent=message
  feedback.classList.toggle('warn310',error)
 }
 const targets=new Map()
 let cache={},lastPage
 try{
  const old=JSON.parse(localStorage.getItem(draftKey))
  if(old?.p){cache=old.pages312||{[old.p]:old};lastPage=old.p}
 }catch{}
 const pager=pages312(id,d.pages,goPage,p=>!!cache[p],saved,guides)
 function readDraft(p=pager.current()){return cache[p]}
 function persist(p){
  const q=cache[p]||Object.values(cache).at(-1)
  if(q)localStorage.setItem(draftKey,JSON.stringify({...q,pages312:cache}))
  else localStorage.removeItem(draftKey)
 }
 $('#lock310').addEventListener('click',()=>{if(xy.length>=2)draft()})

 function draft(){
  if(!area.isConnected||restoring||!canvas.dataset.loaded)return
  if(!edited&&readDraft()&&!$('#restoreDraft310').hidden){
   if(keepDraft||!xy.length)return
   if(!confirm('本页已有未恢复的草稿。用本次描点覆盖草稿？取消可保留原草稿。')){
    keepDraft=true;draftStatus.textContent='原草稿已保留，本次描点尚未暂存'
    return
   }
   $('#restoreDraft310').hidden=true
  }
  edited=true
  const obj={override:!!meta&&!!$('#override39')?.checked,p:+canvas.dataset.loaded,kind:val3('kind3'),axes:[0,1,2,3].map(i=>val3('axis'+i)),logs:val3('scale3'),mode:val3('mode3'),note:val3('note3'),labels:labels310(),xy,refs310:tool.refs(),meta,locked:tool.locked(),fix:$('#fix32').checked}
  try{
   cache[obj.p]=structuredClone(obj)
   pager.update(obj.p)
   persist(obj.p)
   draftStatus.textContent='草稿已存 · P.'+obj.p
   $('#discard310').hidden=false
  }catch{draftStatus.textContent='仅本次标定区内暂存，离开前请另存曲线'}
 }
 function discard(){
  const p=pager.current()
  delete cache[p];targets.delete(p);pager.update(p)
  try{persist(p)}catch{hint('未能清除浏览器中的草稿，请检查存储设置。',true)}
  edited=false;keepDraft=false;draftStatus.textContent='';$('#restoreDraft310').hidden=true;$('#discard310').hidden=true
 }
 $('#discard310').onclick=()=>{if(confirm('清除本页草稿？其他页和已保存曲线不受影响。'))discard()}
 $('#restoreDraft310').onclick=()=>{if(!edited||!canvas.dataset.loaded)restore(readDraft());else hint('已是本页最新草稿，可直接继续描点或预览。')}
 function restore(q){

  if(!q||!Number.isInteger(q.p)||q.p<1||q.p>d.pages||!Array.isArray(q.xy)||!Array.isArray(q.axes))return hint('无法恢复这份草稿，可清除后重新标定。',true)
  restoring=true
  $('#saved3').value='';$('#pg3').value=q.p;$('#kind3').value=q.kind;$('#scale3').value=q.logs;$('#mode3').value=q.mode
  $('#fix32').checked=q.fix!==false;$('#note3').value=q.note
  q.axes.forEach((v,i)=>$('#axis'+i).value=v)
  boxes.innerHTML='<option value="">选择图框</option>';found=[]
  load(q)
  if(q.meta){
   meta=q.meta;$('#info39').hidden=false
   $('#info39').innerHTML='<label><input id="override39" type="checkbox"> 已核对原图并手动更正参数或分支</label>'
  }
  if(q.meta)$('#override39').checked=!!q.override
  restoring=false;edited=true
  draftStatus.textContent='已恢复 · P.'+q.p
  $('#restoreDraft310').hidden=false
  hint('已恢复草稿，请复核坐标、条件和锚点后重新预览。')
 }
 function manual(){
  if(!canvas.dataset.loaded)return hint('请先检查页码并等待原图加载。',true)
  if(meta&&val3('kind3')!=='Custom|custom'&&meta.kind!==val3('kind3')&&!$('#override39')?.checked){
   if(!confirm('自动识别的参数与当前选择不一致。已核对原图并采用当前参数与单位？'))return
   $('#override39').checked=true
  }
  $('#mode3').value='0';previousMode='0';rev++
  if(!xy.length&&!meta&&!val3('saved3')&&[0,1,2,3].map(i=>val3('axis'+i)).join(',')==='-50,175,0,2'){
   for(let i=0;i<4;i++)$('#axis'+i).value=''
  }
  $('#side310').hidden=false;paint();tool.refresh()
  if(xy.length>=2&&!tool.locked()&&[0,1,2,3].every(i=>Number.isFinite(num3('axis'+i))))$('#lock310').click()
  hint(tool.locked()?'手动取点已开启。点选至少两个不同 X 的曲线点，再点「完成描点 · 预览」。':xy.length>=2?'已保留图框，请补齐右侧坐标范围、确认线性或对数轴并锁定。':'先选择参数和单位，再点图框左下角、右上角，填写右侧轴范围后锁定。')
  if(xy.length)draft()
  $('#precision310').scrollIntoView({block:'start'})
 }
 $('#manualMode310').onclick=manual
 $('#newFrame310').onclick=()=>{
  if((xy.length||readDraft())&&!confirm('重新框选将清除图框、描点与本页草稿。已另存的曲线不受影响。'))return
  boxes.value='';$('#saved3').value='';meta=null;$('#info39').hidden=true;xy=[]
  for(let i=0;i<4;i++)$('#axis'+i).value=''
  tool.reset();manual();discard()
 }
 $('#retryPage310').onclick=()=>{img.src='/doc/'+id+'/'+num3('pg3')+'?retry='+Date.now()}
 area.addEventListener('change',e=>{
  if(e.target.matches('#precision310 [data-num],#precision310 [data-on],#kind3,#note3,#mode3,#scale3,#override39,#customFields310 input,[id^=axis],#fix32'))draft()
 })

 $('#find38').onclick=async()=>{
  const token=++rev
  hint('正在识别图框。无需等待，也可直接手动取点。')
  msg.textContent='分析图框、文字与 OCR…'
  try{
   const a=await api('/frames39/'+id+'/'+num3('pg3'))
   if(token!==rev||!area.isConnected)return
   found=a.frames;boxes.innerHTML='<option value="">选择图框</option>'
   found.forEach((v,i)=>boxes.add(new Option('图 '+(i+1)+' · '+(v.y||'?')+' / '+(v.x||'?')+' · 左 '+Math.round(v.xy[0][0]*100)+'% / 顶 '+Math.round(v.xy[1][1]*100)+'%',i)))
   msg.textContent=found.length?'选择图框后请核对坐标和单位':'未找到完整网格，请手工点选左下和右上角'
   hint(found.length?'请选择图框并核对轴范围。':'未找到图框。点击「改用手动取点」，按左下、右上顺序标出图框。',!found.length)
  }catch(e){if(token!==rev||!area.isConnected)return;msg.textContent='本页自动识别失败';hint('无法自动定位。原图仍可用，请改用手动取点或重试识别。',true)}
 }
 boxes.onchange=()=>{
  if(boxes.value===''){meta=null;$('#info39').hidden=true;xy=[];rev++;tool.reset();paint();return}
  const a=found[+boxes.value]
  if(!a){meta=null;$('#info39').hidden=true;xy=[];rev++;tool.reset();paint();return}
  meta=a
  const info=$('#info39')
  info.hidden=false
  const unit={TJ:'°C',VDS:'V',VGS:'V',ID:'A',QG:'nC',t:'s'}
  info.innerHTML=`<b>${esc(a.y||'待核对')}（${esc(a.unit||'?')}） / ${esc(a.x||'待核对')}（${unit[a.x]||'?'}）</b>　${esc(a.via)} · X / Y 匹配刻度 ${a.ticks?.join(' / ')||'—'}
   <p>图例候选　${a.legend.map(v=>esc(v.label)+(v.color?' · '+v.color:'')).join('　')||'未定位独立图例'}</p>
   <div>${esc(a.flags.join(' · '))} ${a.kind?'':' · 该轴组合未自动映射到器件参数，仅供查看。若识别错误请手动更正。'}</div>
   <details><summary>刻度与图中文字</summary>${esc(a.evidence?.join(' / ')||a.via)}</details>
   <label><input id="override39" type="checkbox"> 已核对原图并手动更正参数或分支</label>`
  $('#kind3').value=a.kind||'Custom|custom'
  if(!a.kind)fillLabels310({labels:{title:[a.y,a.x].filter(Boolean).join('–'),xname:a.x,xunit:unit[a.x],yname:a.y,unit:a.unit}})
  xy=a.xy.map(v=>v.slice());rev++
  a.axes.forEach((v,i)=>$('#axis'+i).value=v??'')
  $('#scale3').value=a.logs;$('#mode3').value=isExtra310()?0:2;previousMode=val3('mode3')
  msg.textContent=a.via+' · '+(a.axes.includes(null)?'请补齐缺失刻度并检查对数轴':'刻度为候选值，核对单位与对数轴后预览')
  const old=[...data.series,...(data.suggestions||[])].filter(q=>q.p===num3('pg3')&&q.box&&q.size&&q.axes&&q.k===val3('kind3').split('|')[0])
  for(const z of old){
   const [l,t,r,b]=z.box,[w,h]=z.size
   if(Math.max(Math.abs(l/w-xy[0][0]),Math.abs(b/h-xy[0][1]),Math.abs(r/w-xy[1][0]),Math.abs(t/h-xy[1][1]))>.05)continue
   if(z.logs!==a.logs||z.axes.some((v,i)=>Math.abs(a.axes[i]-v)>Math.max(.00000001,.03*Math.abs(v)))){
    msg.textContent+=' · 与已有候选不一致。原候选 X / Y 为 '+z.axes.map(pretty3).join('，')+'（对数轴 '+(z.logs||'无')+'），请以原图为准'
    break
   }
  }
  tool.reset(a.refs);paint();draft();hint('已选图框。核对坐标后可预览分线或改用手动取点。');$("#precision310").scrollIntoView({block:"start"})
 }
 function goPage(p,q){
  if(!Number.isInteger(p)||p<1||p>d.pages){pager.update();hint('页码请输入 1 至 '+d.pages+' 的整数。已保留原图和描点。',true);return}
  if(!q&&p===pager.current()&&img){pager.update();return}
  if(keepDraft&&xy.length&&!confirm('本次描点尚未暂存，继续切换将丢失这些修改。继续？')){pager.update();return}
  if(readDraft(p)&&!q?.n){
   restore(readDraft(p))
   if(q)hint('已定位第 '+p+' 页，优先恢复本页草稿。要换图请先另存，再重新框选。')
   return
  }
  if(!q)q=targets.get(p)
  if(q?.guide){openGuide(q.guide);return}
  if(q&&!q.n)targets.set(p,q)
  const item=q?.n?q:!q&&saved.find(v=>v.cfg.p===p)
  if(item){$('#saved3').value=String(item.n);$('#saved3').onchange();return}
  $('#saved3').value='';$('#pg3').value=p;boxes.innerHTML='<option value="">选择图框</option>';found=[]
  $('#guideSic')?.querySelectorAll('button').forEach(b=>b.classList.remove('primary'))
  $('#note3').value='';$('#scale3').value=q?.logs||''
  if(q){$('#kind3').value=q.kind;$('#mode3').value='0'}
  for(let i=0;i<4;i++)$('#axis'+i).value=q?.axes?.[i]??''
  msg.textContent='可自动识别本页图框或手动框选。'
  load(q)
  hint(q?q.label+' · 候选图框，请核对参数、单位、轴范围和对数设置。':'第 '+p+' 页 · 请选择图框并核对轴范围。')
 }

 $('#saved3').onchange=()=>{
  found=[];boxes.innerHTML='<option value="">选择图框</option>'
  const c=saved.find(s=>s.n===+val3('saved3'))?.cfg
  if(c){$('#pg3').value=c.p;$('#kind3').value=c.kind;$('#scale3').value=c.logs;$('#mode3').value=c.split?2:+c.auto;$('#fix32').checked=c.fix!==false;$('#note3').value=c.note;c.axes.forEach((v,i)=>$('#axis'+i).value=v)}
  load(c)
 }
 $('#del3').onclick=async()=>{if(+val3('saved3')&&confirm('删除该标定及关联积分结果？')){await api(url,{delete:+val3('saved3')});if(area.isConnected)studioView()}}
 async function run(save){
  const token=++rev
  try{
   if(+canvas.dataset.loaded!==num3('pg3'))throw Error('原图未加载完成，请核对页码并重试')
   if(save&&meta?.flags.some(v=>v.includes('读数冲突'))&&!confirm('两种 OCR 读数冲突。已按原图检查轴端点和量纲？'))return
   if(save&&val3('kind3').startsWith('Z')&&!confirm('已核对热边界、单脉冲分支与坐标？保存将替换该边界的人工标定，可恢复自动结果。'))return
   const override39=!!(meta&&$('#override39')?.checked)
   if(meta&&val3('kind3')!=='Custom|custom'&&(!meta.kind||val3('kind3')!==meta.kind)&&!override39)throw Error('参数与横轴或单位不一致，请核对后手动更正')
   if(save&&!isExtra310()&&meta?.csvOnly&&!override39){
    if(!shown)throw Error('请先选择分支')
    download3(d.name+'-'+meta.x,[[meta.x+(meta.x==='VGS'?'_V':'_A'),shown.k+'_'+shown.unit,shown.label||''],...shown.points]);return
   }
   if(!split()&&xy.length<4)throw Error('锁定图框后至少添加两个曲线点')
   const cfg={save,labels:val3('kind3')==='Custom|custom'?labels310():undefined,refs310:tool.refs(),horizontal39:override39?null:meta?.x,override39,semantic39:!!meta,version:d.version,xy,kind:val3('kind3'),p:num3('pg3'),note:val3('note3'),logs:val3('scale3'),axes:[0,1,2,3].map(i=>num3('axis'+i)),auto:val3('mode3')==='1',split:split(),fix:$('#fix32').checked,branch:select.value===''?null:+select.value}
   $('#save3').disabled=true
   const result=await api(url,cfg)
   if(!area.isConnected||token!==rev)return
   if(save&&edited)discard()
   if(!save)hint('已生成预览。核对橙线及条件后另存曲线。')
   if(save&&result.boundary){window.side38=result.boundary;tab=10;render();return}
   if(save){window.jump310=result.curve?.custom;toast('已加入特性曲线');tab=4;render() }else if(result.branches){
    paint()
    branches=result.branches
    branches.forEach((v,i)=>select.add(new Option('分支 '+(i+1)+' · '+(v.label?v.label+'（'+v.association+'） · ':'')+v.note.split(' · ').pop()+' · 像素支持 '+Math.round(v.support*100)+'%',i)))
    const matches=branches.map((v,i)=>v.label==='Coss'&&v.association==='图例色块'?i:-1).filter(i=>i>=0)
    if(matches.length===1){select.value=String(matches[0]);paint(branches[matches[0]],true)}
    else paint(null,true)
   }else paint(result.curve)
  }catch(e){
   if(!area.isConnected||token!==rev)return
   if(xy.length)draft()
   hint(e.message+'。'+(save?'已保留输入，请核对后重试保存。':val3('mode3')!=='0'?'可改用手动取点，保留原图框。':'请核对坐标范围、单位及锚点。'),true)
   if(save&&shown)$('#save3').disabled=false
  }
 }
 $('#try3').onclick=()=>run(false);$('#save3').onclick=()=>run(true)
 if(data.offline)hint('未读取到历史曲线。可继续手动标定，保存前请确认服务已恢复。',true)
 let openGuide
 if(window.reopen310){
  $('#saved3').value=String(window.reopen310);window.reopen310=null;$('#saved3').onchange()
 }else if(initial){
  $('#pg3').value=initial.p
  if(initial.manualKind){
   $('#kind3').value=initial.manualKind+'|'+({'RDS(on)':'×',Coss:'pF',Qoss:'nC',Eoss:'μJ'})[initial.manualKind]
   for(let j=0;j<4;j++)$('#axis'+j).value=''
   $('#mode3').value='0'
   hint(initial.located?'已定位到图题，请核对坐标并手动框选。':'未可靠定位，当前为参考页。请先选择图页并核对坐标。',!initial.located)
  }
  if(initial.axes){
   $('#kind3').value=initial.kind;$('#scale3').value=initial.logs;$('#mode3').value=initial.kind.startsWith('Z')?2:0
   initial.axes.forEach((v,i)=>$('#axis'+i).value=v)
   $('#note3').value=initial.note
  }
  load(initial)
 }else if(lastPage&&d.tech!=='SiC'){
  restore(readDraft(lastPage))
 }else if(d.tech==='SiC'){
  const bar=document.createElement('div')
  bar.className='tools3';bar.id='guideSic'
  $('#precision310').before(bar)
  openGuide=q=>{

   edited=false;meta=null;found=[];boxes.innerHTML='<option>选择图框</option>'
   $('#saved3').value='';$('#info39').hidden=true
   $('#pg3').value=q.p
   const s=q.s
   targets.set(q.p,{guide:q})
   $('#kind3').value=q.k+'|'+(s?.unit||({Coss:'pF',Qoss:'nC',Eoss:'μJ','RDS(on)':'×'})[q.k])
   $('#mode3').value='0';$('#scale3').value=s?.logs||'';$('#note3').value=s?.k==='RDS(on)'?s.note:''
   for(let j=0;j<4;j++)$('#axis'+j).value=s?.axes[j]??''
   let frame=[]
   if(s){
    const [l,t,r,b]=s.box,[w,h]=s.size
    frame=[[l/w,b/h],[r/w,t/h]]
   }
   load({xy:frame,source:s})
   hint('P.'+q.p+' · '+q.k+(s?' 候选图框和坐标已载入。核对后锁定描点，或重新框选。':' 仅定位到图题，请核对单位并手动框选。'))
   bar.querySelectorAll('button').forEach(b=>b.classList.toggle('primary',b.dataset.key===q.k+q.p))
  }
  if(guides.length){
   bar.textContent='原图定位'
   for(const q of guides){
    const btn=document.createElement('button')
    btn.dataset.key=q.k+q.p;btn.textContent=q.k+' · P.'+q.p+(q.s?'':' · 仅图题')
    btn.onclick=()=>goPage(q.p,{guide:q});bar.append(btn)
   }
    if(lastPage)restore(readDraft(lastPage));else openGuide(guides[0])
  }else{
   const p=data.series[0]?.p||1
   $('#pg3').value=p
   for(let j=0;j<4;j++)$('#axis'+j).value=''
   bar.textContent='未定位到可靠曲线页。请选择原图所在页，当前为手册预览。'
   for(let i=1;i<=d.pages;i++){
    const btn=document.createElement('button');btn.textContent='P.'+i
    btn.onclick=()=>{$('#pg3').value=i;$('#pg3').onchange()};bar.append(btn)
   }
    if(lastPage)restore(readDraft(lastPage));else load()
  }
 }else goPage(num3('pg3'))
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

