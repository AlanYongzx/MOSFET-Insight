'use strict'
// Surface the distinction between printed ratings, extracted trajectories and integrals.
function recognition310(device){
 const overview=document.createElement('section')
 overview.className='panel rec310'
 overview.innerHTML=`<div class="recHead"><b>识别结果</b><span role="status">正在核对原图…</span><button id="open312">多曲线识别与核对 ↗</button><button id="refresh310">重新识别</button></div><div class="recGrid"></div><div class="recTips"></div>`
 $('#view .panel').before(overview)
 const status=overview.querySelector('[role=status]'),tips=overview.querySelector('.recTips')
 function button(parent,title,fn){
  const btn=document.createElement('button')
  btn.type='button';btn.textContent=title;btn.onclick=fn;parent.append(btn)
  return btn
 }
 const candidates=(device.ocrRows||[]).filter(o=>!device.items.some(t=>t.k===o.k&&t.p===o.p))
 if(candidates.length){
  const details=document.createElement('details')
  details.open=true
  details.innerHTML=`<summary>图片表格 · ${candidates.length} 项待确认</summary><p>点击数值打开原页，核对单位、测试条件及 Min / Typ / Max。保存前不参与计算。</p>`
  for(const item of candidates)button(details,item.k+' '+item.vals.filter(v=>v!=null).join(' / ')+' '+item.u,()=>entry310(null,false,item.k,item))
  overview.after(details);details.className='panel lab recPending'
 }
 $('#open312').onclick=()=>{tab=12;render()}
 const refresh=$('#refresh310')
 refresh.onclick=async()=>{
  refresh.disabled=true;status.textContent='正在读取原始 PDF…'
  try{
   const a=await api('/refresh310/'+device.id,{version:device.version})
   if(!overview.isConnected)return
   const j=docs.findIndex(o=>o.id===device.id)
   if(j<0)return
   docs[j]=d=a.device;render()
   toast('重新识别完成 · 新增 '+a.added+' 条参数，已保留原记录及手动标定')
  }catch(e){status.textContent=e.message;refresh.disabled=false}
 }
 return data=>{
  if(!overview.isConnected||d!==device||refresh.disabled)return
  const grid=overview.querySelector('.recGrid')
  grid.replaceChildren();tips.replaceChildren()
  const series=[...(data?.series||[]),...(data?.suggestions||[])]
  const keys=['RDS(on)','Coss','Qoss','Eoss']
  let direct=0
  for(const key of keys){
   const cell=document.createElement('div');grid.append(cell)
   const s=series.find(v=>v.k===key&&v.base==null&&v.custom)||series.find(v=>v.k===key&&v.base==null)
   const p=s?.p||data?.pages?.find(row=>row[1].includes(key)&&(row[0]>1||device.pages===1))?.[0]
   const item=device.items.find(v=>v.k===key)
   const integrated=series.some(v=>v.k===key&&v.base!=null)||data?.estimates?.some(v=>v.k===key)
   const candidate=s&&data.suggestions?.includes(s)
   const label=s?(candidate?'候选待核对':s.custom?'手动标定':'原图轨迹'):integrated?'仅积分估算':p?'仅定位图页':item?'仅有表值':'未提取'
   if(s)direct++
   cell.innerHTML=`<div><b>${key}</b><span class="${s?'hasTrace':''}">${label}</span></div>`
   if(s){
    const from=s.points[0][0],to=s.points.at(-1)[0]
    const axis=key==='RDS(on)'?' °C':' V'
    cell.insertAdjacentHTML('beforeend',`<small>P.${s.p} · ${fmt(from)} – ${fmt(to)}${axis}</small>`)
    button(cell,candidate?'核对并标定 ↗':'查看曲线 ↗',()=>{
     if(candidate){review31(s);return}
     window.jump310=s.custom;window.jumpKind310=key;tab=4;render()
    })
   }else{
    cell.insertAdjacentHTML('beforeend',`<small>${p?'候选图页 P.'+p:item?'参数表 P.'+item.p:'可从原图补充'}</small>`)
    button(cell,p?'打开图页 ↗':'手动标定 ↗',()=>{
     window.pending31={p:p||data?.pages?.find(row=>row[0]>1&&row[1].includes("Coss"))?.[0]||Math.min(device.pages,Math.max(2,item?.p||2)),manualKind:key,located:!!p};tab=7;render()
    })
   }
  }
  const flags=data?.physics?.filter(v=>v.flag)||[]
  if(flags.length){
   const note=document.createElement('p')
   note.textContent=flags.length+' 项交叉校验偏差较大，请核对原图、单位和测试条件。'
   button(note,'查看偏差 ↗',()=>{tab=4;render()})
   tips.append(note)
  }
  status.textContent=data?.manualOnly?'自动读取未完成，已显示手动记录':direct+' / 4 类有直接轨迹 · 候选另存后参与计算'
  const missing=['VDSS','IDM','RDS(on)','Qg','TJ','RθJC'].filter(k=>!device.items.some(v=>v.k===k))
  if(missing.length){
   tips.append('待补参数 ')
   for(const k of missing)button(tips,'＋ '+k,()=>entry310(null,false,k,candidates.find(v=>v.k===k)))
  }
  if(data?.errors?.length){
   const note=document.createElement('p');note.textContent=data.errors.join(' · ');tips.append(note)
  }
 }
}
