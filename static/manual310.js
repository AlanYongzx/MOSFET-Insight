'use strict'
const draftKey310=id=>'insight-curve-draft-'+id
function failure310(area,why){
 if(!area.isConnected)return
 area.innerHTML='<div class="panel pad ux310"><b>自动读取未完成</b><p>'+esc(why)+'</p><button data-tab="7">手动标定曲线</button> <button data-tab="2">查看原始手册</button> <button data-tab="0">补录参数</button></div>'
}
function entry310(index=null,profile=false,preferred=null,candidate=null){
 const device=d,item=device.items[index],url='/manual310/'+device.id
 let fields
 const field=(k,label,v='')=>`<label>${label}<input required maxlength="80" id="m${k}" value="${esc(v)}"></label>`
 modal.innerHTML=`<div class="bar"><h2>${profile?'编辑器件信息':item?'编辑补录参数':'手动补录参数'}</h2><button id="cancelEntry">关闭 ×</button></div>
 <div class="split"><div class="preview"><div class="sheet"><img id="entryImg" alt="原始手册"></div></div>
 <form id="entry310" class="pad"><div class="tools3"><button type="button" id="backPage">上页</button>
 <label>原文页码 / ${device.pages}<input type="number" min="1" max="${device.pages}" required id="entryPage" value="${item?.p||candidate?.p||page||1}"></label>
 <button type="button" id="forwardPage">下页</button><button type="button" id="entryZoom">放大</button></div>
 ${profile?['name','brand','pkg','tech'].map((k,i)=>field(k,['型号','厂商','封装','材料（Si 或 SiC 等）'][i],device[k])).join(''):`
 <label>参数及单位<select required id="entryKind"></select></label>
 <p id="entryHelp"></p><div class="row">${names.map((n,j)=>`<label>${n}<input id="entry${j}" type="number" step="any" value="${item?.vals[j]??candidate?.vals[j]??''}"></label>`).join('')}</div>
 <label>测试条件或脚注<textarea id="entryNote" rows="3" maxlength="2000" placeholder="如 TC = 25 °C，脉宽 100 µs">${esc(item?.c||candidate?.c||'')}</textarea></label>`}
 <p id="entryError" class="bad" role="alert"></p>
 <button id="commitEntry" class="primary">保存到本地</button> ${item?'<button type="button" class="danger" id="removeEntry">删除补录</button>':''}</form></div>`
 modal.showModal()
 const num=$('#entryPage'),form=$('#entry310'),err=$('#entryError'),commit=$('#commitEntry')
 $('#cancelEntry').onclick=()=>modal.close()
 function preview(){if(num.checkValidity())$('#entryImg').src='/doc/'+device.id+'/'+num.value}
 num.onchange=preview;preview()
 $('#backPage').onclick=()=>{num.stepDown();preview()}
 $('#forwardPage').onclick=()=>{num.stepUp();preview()}
 $('#entryZoom').onclick=()=>{const sheet=$('#detail .sheet');sheet.style.width=sheet.style.width?'':'175%'}
 if(!profile){
  const menu=$('#entryKind')
  commit.disabled=true
  api('/manual310').then(data=>{
   fields=data
   for(const [k,[group,label,unit]] of Object.entries(data))menu.add(new Option(k+' · '+label+' ('+unit+')',k))
   menu.value=item?.k||preferred||['VDSS','IDM','ID','RDS(on)','Qg','TJ'].find(k=>!device.items.some(q=>q.k===k))||'VDSS'
   menu.onchange=()=>{
    const k=menu.value,unit=fields[k][2]
    $('#entryHelp').textContent='单位 '+unit+' · '+(k==='VDSS'?'按原文填写 Min，保留极性':['IDM','ID','TJ'].includes(k)?'请在 Max 栏填写额定值':'按原文列填写，空白值留空')
   }
   menu.onchange();commit.disabled=false
   if(candidate){
    modal.querySelector('h2').textContent='核对图像表格 · '+candidate.k
    commit.textContent='已核对，保存为补录值'
    err.textContent='请核对原页单位、列序及条件。图片表格可能存在小数点误读。'
   }
  }).catch(()=>{err.textContent='当前服务未加载补录功能，请使用新版启动入口。'})
 }
 async function save(remove=false){
  const body={version:device.version,index,remove}
  if(profile)body.profile=Object.fromEntries(['name','brand','pkg','tech'].map(k=>[k,$('#m'+k).value]))
  else Object.assign(body,{k:$('#entryKind').value,p:num.valueAsNumber,c:$('#entryNote').value,vals:names.map((_,j)=>$('#entry'+j).valueAsNumber)})
  commit.disabled=true
  try{
   const updated=await api(url,body)
   const pos=docs.findIndex(o=>o.id===device.id)
   if(pos>=0)docs[pos]=updated
   if(d?.id!==device.id)return
   d=updated;modal.close();filter=query='';$('#search').value='';render();toast(remove?'已删除补录':'已保存到本地器件库')
  }catch(e){err.textContent=e.message;commit.disabled=false}
 }
 form.onsubmit=e=>{e.preventDefault();save()}
 if(item)$('#removeEntry').onclick=()=>{if(confirm('只删除这条手动补录记录？'))save(true)}
}
function actions310(){
 const panel=$('#view .panel')
 if(!panel)return
 const empty=!d.items.length
 panel.insertAdjacentHTML('beforebegin',`<div class="ux310"><div><b>${empty?'没有识别到参数，仍可使用原始手册':'核对与补录'}</b><small>${empty?'可对照 PDF 录入参数，或直接标定曲线。':'点击表格行修订已有值，遗漏的参数可单独补录。'}</small></div>
 <button id="profile310">编辑器件信息</button><button id="addParam310" class="primary">＋ 补录参数</button><button data-tab="7">手动标定曲线</button></div>`)
 $('#profile310').onclick=()=>entry310(null,true)
 $('#addParam310').onclick=()=>entry310()
}
async function curvesOrManual310(id){
 try{return await api('/curves/'+id)}
 catch(e){return await api('/manual310/'+id)}
}
