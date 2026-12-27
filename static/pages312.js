'use strict'
function pages312(id,total,go,hasDraft,saved,guides){
 const root=$('#precision310'),input=$('#pg3'),bar=document.createElement('div')
 bar.className='pages312'
 bar.innerHTML=`<button type="button" aria-expanded="false" aria-controls="thumbs312">▦ 缩略图</button>
 <button id="prev312" title="Page Up">上一页</button><span class="number312"> / ${total}</span><button id="next312" title="Page Down">下一页</button>
 <select id="target312" aria-label="跳转到目标曲线"><option value="">目标曲线 · 正在定位…</option></select>
 <div id="thumbs312" hidden></div>`
 root.prepend(bar)
 const toggle=bar.firstElementChild,drawer=$('#thumbs312'),target=$('#target312'),items=[],buttons=[]
 let current=1
 input.parentElement.remove()
 bar.querySelector('span').prepend(input)
 input.min=1;input.max=total;input.step=1;input.setAttribute('aria-label','PDF 页码')
 function update(p=current){
  current=p;input.value=p
  $('#prev312').disabled=p<=1;$('#next312').disabled=p>=total
  buttons.forEach((b,i)=>{
   b.setAttribute('aria-current',i+1===p?'page':'false')
   b.lastChild.textContent='第 '+(i+1)+' 页'+(hasDraft(i+1)?' · 草稿':saved.some(s=>s.cfg.p===i+1)?' · 已存':'')
  })
 }
 function show(on){
  drawer.hidden=!on;toggle.setAttribute('aria-expanded',String(on))
  if(!on)return
  if(!buttons.length)for(let p=1;p<=total;p++){
   const btn=document.createElement('button'),img=new Image()
   img.loading='lazy';img.alt='P.'+p;img.src='/tile310/'+id+'/'+p+'?l=0&t=0&r=1&b=1&s=240'
   btn.append(img,document.createElement('span'));drawer.append(btn);buttons.push(btn)
   btn.onclick=()=>jump(p)
  }
  update();drawer.scrollTop=buttons[current-1].offsetTop-8
 }
 function jump(p,q){
  show(false);go(p,q);$('#paper3').focus({preventScroll:true})
 }
 toggle.onclick=()=>show(drawer.hidden)
 $('#prev312').onclick=()=>jump(current-1)
 $('#next312').onclick=()=>jump(current+1)
 input.onchange=()=>go(input.valueAsNumber)
 input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();input.blur();$('#paper3').focus({preventScroll:true})}}
 const abort=new AbortController()
 const watcher=new MutationObserver(()=>{if(!root.isConnected){abort.abort();watcher.disconnect()}})
 watcher.observe(document.body,{subtree:true,childList:true})
 document.addEventListener('pointerdown',e=>{if(!drawer.hidden&&!drawer.contains(e.target)&&!toggle.contains(e.target))show(false)},{signal:abort.signal})
 document.addEventListener('keydown',e=>{
  if(!root.isConnected||!root.getClientRects().length)return
  if(e.key==='Escape'&&!drawer.hidden){show(false);e.stopPropagation();toggle.focus();return}
  if(!['PageUp','PageDown'].includes(e.key)||e.ctrlKey||e.altKey||e.metaKey||e.target.closest('input,textarea,select,[contenteditable]'))return
  const rect=root.getBoundingClientRect()
  if(rect.bottom<0||rect.top>innerHeight)return
  e.preventDefault();const p=current+(e.key==='PageUp'?-1:1)
  if(p>=1&&p<=total)jump(p)
 },{signal:abort.signal})
 target.onchange=()=>{const q=items[target.value];target.value='';if(q)jump(q.p,q)}
 function add(q,label){
  if(!(q.p>=1&&q.p<=total))return
  target.add(new Option('P.'+q.p+' · '+label,items.length));items.push(q)
 }
 for(const {cfg,n} of saved)add({...cfg,n},'已存 · '+(cfg.labels?.title||cfg.kind)+' '+(cfg.note||''))
 for(const g of guides)add({p:g.p,guide:g},g.k+' · 推荐页')
 const kinds={output:['ID–VDS|A','输出特性'],transfer:['ID–VGS|A','转移特性'],capacitance:['Coss|pF','Coss 电容'],rds:['RDS(on)|×','RDS(on)'],qoss:['Qoss|nC','Qoss'],eoss:['Eoss|μJ','Eoss'],energy_v:['','开关能量–电压'],energy_i:['','开关能量–电流']}
 api('/charts312/'+id).then(g=>{
  if(!root.isConnected)return
  const seen=new Set()
  for(const a of g.panels){
   const key=a.p+'-'+a.fig
   if(a.fig&&seen.has(key))continue
   seen.add(key)
   if(!g.sizes?.[a.p-1]||a.box?.length!==4||!a.box.every(Number.isFinite))continue
   const [w,h]=g.sizes[a.p-1],[l,t,r,b]=a.box
   const [kind,name]=kinds[a.kind]||['',/safe operat/i.test(a.title)?'SOA':/thermal/i.test(a.title)?'Zth':/gate charg/i.test(a.title)?'Qg':'']
   const label=[a.fig?'图 '+a.fig:'',name,a.title].filter(Boolean).join(' · ')
   let unit=a.yunit==='mΩ'&&a.kind==='rds'?'RDS(on)|mΩ':kind
   if(unit&&a.yunit&&a.yunit.replace('µ','μ')!==unit.split('|')[1])unit=''
   const q={p:a.p,kind:unit||'Custom|custom',labels:{title:a.title,xunit:a.xunit,unit:a.yunit},axes:a.axes,logs:a.logs,xy:[[l/w,b/h],[r/w,t/h]],label}
   add(q,label)
  }
 }).catch(()=>{}).finally(()=>{
  target.options[0].text=items.length?'目标曲线 · 跳转至图框':'未定位曲线 · 请用缩略图'
  target.disabled=!items.length
 })
 return {update,current:()=>current}
}
