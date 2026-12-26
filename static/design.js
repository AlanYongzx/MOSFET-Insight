'use strict';
async function engineering(heat){
 const view=$('#view'),device=d
 view.innerHTML='<div class="panel empty">读取器件曲线…</div>'
 let data
 try{data=await curvesOrManual310(device.id)}catch(e){failure310(view,e.message);return}
 if(!view.isConnected)return
 const src=Physics.sources(device,data.series)
 if(heat&&(!src.thermal.length||!src.theta||!Number.isFinite(src.tmax))){
  view.innerHTML=`<div class="panel pad ux310"><h2>补齐热设计条件</h2>
  ${src.thermal.length?'':`<p>需要覆盖 25 °C 的 RDS(on) 结温曲线。可标定绝对值（mΩ），或为归一化曲线补录同栅压的基准电阻（Typ 或 Max）。曲线备注写明栅压，例如 10 V，参数条件示例为 VGS=10V, TJ=25°C。请按原文填写。</p><button data-tab="7">标定温度曲线</button> <button data-need="RDS(on)">补录基准电阻</button>`}
  ${Number.isFinite(src.tmax)?'':'<p>缺少最高结温，请按原表填写 Max。</p><button data-need="TJ">补录 TJ</button>'}
  ${src.theta?'':'<p>请核对结壳热阻，填写 Typ 或 Max。</p><button data-need="RθJC">补录 RθJC</button>'}
  <button data-tab="2">查看原始手册</button></div>`
  view.querySelectorAll('[data-need]').forEach(btn=>btn.onclick=()=>entry310(null,false,btn.dataset.need))
  return
 }
 const key=(heat?'heat-':'zvs-')+device.id
 let saved=null
 try{saved=JSON.parse(localStorage.getItem(key)||'null')}catch{toast('无法读取旧工况，已载入示例。')}
 const ex=heat?{model:'0',mode:'ambient',rms:8,ref:40,other:1,jc:src.theta,cs:.3,sa:4}:
 {source:src.charges.length?'0':'manual',spike:0,derate:100,bus:src.rating>=500?400:24,dead:150,reserve:20,current:2,slope:0,parallel:1,cp:30,fill:'strict',manual:'',low:''}
 let point={...ex,...saved},result
 const n=(id,title,min=0)=>'<label data-field="'+id+'">'+title+'<input type="number" step="'+(id==='parallel'?1:'any')+'" min="'+min+'" name="'+id+'" value="'+esc(point[id])+'"></label>'
 const select=(id,title,a)=>'<label class="wide" data-field="'+id+'">'+title+'<select name="'+id+'">'+a.map(([v,t])=>'<option value="'+esc(v)+'" '+(String(point[id])===String(v)?'selected':'')+'>'+esc(t)+'</option>').join('')+'</select></label>'
 const fields=heat?
 select('model','RDS(on) 温度曲线与基准',src.thermal.map((m,i)=>[i,m.label]))+
 select('mode','稳态散热路径',[['ambient','已知环境温度 · 单管独立散热器'],['case','已知壳温 · 仅结到壳'],['fixed','指定结温 · 查热态电阻和损耗']])+
 n('rms','单管整周期沟道 RMS / A')+n('other','单管其他芯片损耗 / W')+n('ref','参考温度 / °C',-273)+n('jc','RθJC / K/W',.00001)+n('cs','RθCS / K/W')+n('sa','RθSA / K/W'):
 select('source','单管 Qoss 来源',[...src.charges.map((m,i)=>[i,m.label]),['manual','手动输入当前电压下的总 Qoss']])+
 select('fill','缺失低压段的处理',[['strict','仅算下限 · 不外推'],['known','补入已知的低压段电荷'],['estimate','按首点 Coss 恒定估算']])+
 n('low','缺失段单管电荷 / nC')+n('manual','单管总 Qoss / nC')+
 n('bus','母线电压 / V',.001)+n('spike','尖峰增量 / V')+n('derate','最大耐压利用率 / %',.01)+n('parallel','每个开关位置并联数',1)+n('cp','节点附加电容 / pF')+n('current','换流起始电流 / A',-1e5)+n('dead','设定死区 / ns',.001)+n('reserve','不可用时间 / ns')+n('slope','电流斜率 / A/μs',-1e6)
 view.innerHTML='<div class="bar engbar"><h2>'+(heat?'热态导通与稳态结温':'半桥换流与死区分析')+'</h2><div class="actions"><span id="state" class="badge">'+(saved?'本机已保存':'示例工况')+'</span><button id="example">载入示例</button><button id="report">↓ 计算记录</button></div></div><div class="eng"><div class="panel pad"><form class="inputs">'+fields+'</form><p id="limits"></p><small>'+(heat?'电流按单只管的完整周期统计。其他损耗可包含开关和反向导通损耗，避免重复计入。独立散热器模型不含热耦合。':'对称半桥，两侧同型号、同并联数。正电流表示帮助本次换流。不可用时间为自行评估的时序扣减量，示例仅供试算。')+'</small></div><div class="panel pad" id="answer12"></div></div>'
 const form=view.querySelector('form'),out=$('#answer12')
 const visible=(id,yes)=>form.querySelector('[data-field="'+id+'"]').hidden=!yes
 const f=x=>x==null?'—':String(+x.toPrecision(5))
 const box=(label,v,unit)=>'<div><small>'+label+'</small><strong>'+f(v)+' <span>'+unit+'</span></strong></div>'
 function renderPoint(){
  const o=point
  $('#report').disabled=true
  try{
   if(heat){
    const amb=o.mode==='ambient',fixed=o.mode==='fixed',m=src.thermal[o.model]
    visible('jc',!fixed);visible('cs',amb);visible('sa',amb)
    form.elements.ref.parentNode.firstChild.nodeValue=fixed?'指定结温 Tj / °C':amb?'环境温度 Ta / °C':'外壳温度 Tc / °C'
    $('#limits').textContent='手册 RθJC '+(src.jc.vals[2]!=null?'Max':'Typ')+' '+src.theta+' K/W · P.'+src.jc.p+'。最高结温 '+src.tmax+' °C。'+(m?'温度图 P.'+m.s.p+' / 图 '+m.s.fig+'。'+(m.base?'基准 P.'+m.base.p+' · '+m.base.c:''):'')
    const pulse=device.items.filter(i=>i.k==='IDM'&&!i.conflict).map(i=>Math.abs(i.vals[2])).filter(x=>x>0)
    const pulseAlert=pulse.length&&o.rms>Math.max(...pulse)
    result=Physics.heat(src,o)
    if(pulseAlert)result.warning='电流有效值超过所列脉冲电流 IDM，计算仅供数学估算，请核对原表、脉宽和安全工作区。'
    const r=result
    out.innerHTML='<div class="between"><h2>稳态估算</h2><span class="badge">'+r.trace.length+' 次迭代收敛</span></div><div class="metrics12">'+box('结温 Tj',r.t,'°C')+box('热态导通损耗',r.p,'W')+box('热态 RDS(on)',r.r,'mΩ')+box('最高结温余量',r.margin,'°C')+'</div>'+
    chart12(r.trace.map((p,i)=>[i+1,p.next]),'迭代次数','Tj / °C')+
    '<p>25 °C 基准 '+f(r.r25)+' mΩ，导通损耗 '+f(r.p25)+' W。芯片总损耗 '+f(r.total)+' W，热阻合计 '+f(r.theta)+' K/W。</p>'+
    '<small>Tj = Tref + Rθ × (Irms² × RDS(on)(Tj) + P其他)。'+(m.base?'归一化曲线以 25 °C 重标定，基准和温度图的测试电流可能不同。':'直接插值绝对电阻曲线。')+'使用 Max 基准也不构成高温保证值。</small>'+
    '<details class="proof"><summary>查看迭代过程</summary><div class="scroll"><table><tr><th>步</th><th>Tj 输入 °C</th><th>mΩ</th><th>导通 W</th><th>Tj 输出 °C</th></tr>'+r.trace.map((p,i)=>'<tr><td>'+(i+1)+'</td><td>'+f(p.t)+'</td><td>'+f(p.r)+'</td><td>'+f(p.p)+'</td><td>'+f(p.next)+'</td></tr>').join('')+'</table></div></details>'
    if(fixed){
     out.querySelector('h2').textContent='指定结温估算'
     out.querySelector('.badge').textContent='按温度插值'
     out.querySelector('.graph12').remove();out.querySelector('details').remove()
     out.querySelector('p').textContent='25 °C 基准 '+f(r.r25)+' mΩ，导通损耗 '+f(r.p25)+' W。芯片总损耗 '+f(r.total)+' W。指定结温下不求解散热路径。'
     out.querySelector(':scope > small').textContent='P导通 = Irms² × RDS(on)(Tj)。归一化曲线以 25 °C 重标定，基准和温度图的测试电流可能不同。'
    }
    if(result.warning)out.insertAdjacentHTML('afterbegin','<p class="bad" role="alert">'+esc(result.warning)+'</p>')
   }else{
    const s=src.charges[o.source]?.s
    visible('manual',!s);visible('fill',s?.base>0);visible('low',s?.base>0&&o.fill==='known')
    $('#limits').textContent=s?'P.'+s.p+' 图 '+s.fig+' · 电压覆盖 '+f(s.points[0][0])+' – '+f(s.points.at(-1)[0])+' V。'+(s.base>0?'缺少 0 – '+f(s.base)+' V 的电荷。':''):'请输入当前母线电压下的单管总电荷，改变母线电压后需重填。'
    if(!(Number.isFinite(o.spike)&&o.spike>=0&&o.derate>0&&o.derate<=100&&o.bus+o.spike<src.rating*o.derate/100))throw Error('含尖峰电压达到耐压限制或输入无效')
    result=Physics.zvs(src,o)
    const r=result,lower=r.partial?'下限':'',bad=r.reverse||r.partial||r.ratio<1
    out.innerHTML='<div class="between"><h2>换流电荷初筛</h2><span class="badge '+(bad?'bad':'')+'">'+r.status+'</span></div><div class="metrics12">'+box('最小起始电流'+lower,r.min,'A')+box('最短设定死区'+lower,r.requested,'ns')+box('节点所需电荷'+lower,r.need,'nC')+box('可用死区',r.t,'ns')+'</div>'+
    chart12(r.sweep,'可用死区 / ns','最小起始电流'+lower+' / A',[r.t,r.min])+
    '<p>'+r.basis+' · 单管 '+f(r.single)+' nC'+(r.low?'，含补入 '+f(r.low)+' nC':'')+'。'+(r.reverse?'电流方向不符，不能按完整死区累计电荷。':'可用电荷 '+f(r.available)+' nC'+(r.partial?'。':'，电荷比 '+f(r.ratio)+'。'))+'</p>'+
    '<p>'+(r.tc==null?'当前方向或斜率下无法完成换流。':'纯换流时间'+lower+' '+f(r.tc)+' ns，另加扣减 '+f(o.reserve)+' ns。')+(r.until!=null?'电流过零点 '+f(r.until)+' ns。':'')+'</p>'+
    (r.partial||r.reverse?'':'<p>起始电流余量 '+f(r.currentMargin)+' A · '+(r.slack==null?'此斜率下可用电荷不足':'死区时间余量 '+f(r.slack)+' ns')+'。</p>')+
    '<small>Q需 = 2N Qoss + C附加 V。按 i(t) = I₀ + at 积分，并要求整个有效窗口内电流不反向。图中圆点为当前窗口的电流门槛。'+(r.partial?'缺失低压段，仅给出必要下限。':'')+'未校验谐振能量、驱动延时分布或开通前 VDS，不能据此确认 ZVS 或直接设定硬件死区。</small>'
   }
   $('#report').disabled=false
  }catch(e){result=null;out.innerHTML='<h2 class="bad">未得到有效结果</h2><p>'+esc(e.message)+'</p><small>已停止计算，未沿用上一次的输出。</small>'}
 }
 form.onsubmit=e=>e.preventDefault()
 form.oninput=e=>{
  const x=e.target
  if(x.name==='bus'){point.manual='';form.elements.manual.value=''}
  point[x.name]=x.type==='number'?(x.value===''?null:x.valueAsNumber):x.value
  try{localStorage.setItem(key,JSON.stringify(point));$('#state').textContent='本机已保存'}
  catch{$('#state').textContent='存储不可用，工况未保存'}
  renderPoint()
 }
 $('#example').onclick=()=>{localStorage.removeItem(key);engineering(heat)}
 $('#report').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify({name:d.name,sha256:d.id,version:d.version,analysis:heat?'steady thermal':'ZVS charge screen',input:point,source:heat?src.thermal[point.model]:src.charges[point.source],result,units:'A, A/μs, V, ns, pF, nC, °C, K/W, mΩ, W'},null,2)],{type:'application/json'}))
  a.download=d.name+(heat?'-thermal':'-zvs')+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
 }
 renderPoint()
}
function chart12(a,xl,yl,mark){
 const ys=a.map(p=>p[1]),min=Math.min(...ys),max=Math.max(...ys),lo=a[0][0],hi=a.at(-1)[0]
 const pad=Math.max((max-min)*.09,.001),x=u=>65+437*(u-lo)/(hi-lo||1),y=v=>187-153*(v-min+pad)/(max-min+2*pad)
 let g=''
 for(let i=0;i<4;i++){
  const v=min+(max-min)*i/3
  if(i&&max===min)break
  g+='<path d="M65 '+y(v)+'H502" stroke="#dce8ed"/><text x="58" y="'+(y(v)+4)+'" text-anchor="end">'+(+v.toPrecision(4))+'</text>'
 }
 return '<svg class="graph12" viewBox="0 0 530 240"><text x="65" y="18">'+yl+'</text>'+g+'<polyline fill="none" stroke="#008372" stroke-width="2.6" points="'+a.map(([u,v])=>x(u)+','+y(v)).join(' ')+'"/>'+[mark||a.at(-1)].map(([u,v])=>'<path d="M'+x(u)+' '+y(v)+'V190" stroke="#dc8d49" stroke-dasharray="4 3"/><circle cx="'+x(u)+'" cy="'+y(v)+'" r="5" fill="#df792d"/>').join('')+'<text x="65" y="208">'+(+lo.toPrecision(4))+'</text><text x="502" y="208" text-anchor="end">'+(+hi.toPrecision(4))+'</text><text x="280" y="230" text-anchor="middle">'+xl+'</text></svg>'
}
