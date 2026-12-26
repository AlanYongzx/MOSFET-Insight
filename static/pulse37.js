'use strict'
function pulse37(area,s,device,url){
 const anchor=area.querySelectorAll('section')[2]
 anchor.insertAdjacentHTML('beforebegin',`<section class="panel lab nl34" id="pulse37">
 <div class="between"><h2>任意功率波形 · 瞬态电热耦合</h2><button id="template37">↓ CSV 示例</button></div>
 <p>沿用上方 Foster 网络、${s.boundary==='JA'?'环境温度':'壳温'}和结温上限。初始结温等于${s.boundary==='JA'?'环境温度':'壳温'}，重复时保留热状态。此处独立计算，不使用矩形包络和下方损耗预算。</p>
 <p>两列输入时间与已知实际管耗。需要温度反馈时追加第 3、4 列，分别填 25 °C 导通和开关损耗。各列功率相加，请勿重复计入。</p>
 <div class="fields"><label>导入 CSV / TXT<input type="file" id="file37" accept=".csv,.txt,.tsv"></label>${options3('unit37','时间单位',[['ms','ms'],['s','s'],['us','μs'],['ns','ns']])}
 ${options3('interp37','采样点之间',[['linear','线性插值'],['hold','零阶保持 · 左值']])}${field3('reps37','重复次数',1)}
 ${field3('alpha37','导通系数 / K⁻¹',.005)}${field3('beta37','开关系数 / K⁻¹',.001)}</div>
 <textarea id="data37" aria-label="功率波形" rows="7" style="box-sizing:border-box;width:100%;padding:12px;border:1px solid #aac6d0;border-radius:8px;color:#153a50;background:#f6fafc;font:14px/1.5 Consolas,monospace"></textarea>
 <p>从 0 开始，时间严格递增，非负功率单位 W。支持非等间隔，含重复最多 50 000 行。零阶保持的末行只标记结束时间。示例数据仅用于试算。</p>
 <button class="primary3" id="run37">计算瞬态结温</button> <button id="out37" disabled>↓ 温度与功率 CSV</button><div id="res37" aria-live="polite"></div></section>`)
 const input=$('#data37'),out=$('#out37'),res=$('#res37'),F=pretty3
 const example=[['time_ms','fixed_W','cond25_W','sw25_W'],[0,0,0,0],[.1,1,6,2],[.4,1,5,4],[.41,0,0,0],[1,0,0,0],[1.2,2,12,4],[2,1,7,3],[2.5,0,0,0],[5,0,0,0]]
 input.value=example.map(r=>r.join(',')).join('\n')
 $('#template37').onclick=()=>download3('power-example',example)
 let serial=0
 function clear(){serial++;res.textContent='';out.disabled=true;out.onclick=null}
 area.addEventListener('input',clear)
 function error(e){res.innerHTML=`<p class="issue34 attention34">${esc(e.message)}</p>`}
 $('#file37').onchange=async e=>{
  const f=e.target.files[0];if(!f)return
  clear();input.value=''
  const id=serial
  try{
   if(f.size>8000000)throw Error('文件超过 8 MB')
   const text=await f.text()
   if(id!==serial)return
   input.value=text
   const m=text.trim().match(/^"?time[_ (]+(ms|us|μs|µs|ns|s)\b/i)
   if(m)$('#unit37').value=m[1].toLowerCase().replace(/[μµ]/,'u')
  }catch(e){error(e)}
 }
 function parse(){
  const scale={s:1,ms:1e-3,us:1e-6,ns:1e-9}[val3('unit37')]
  const rows=[]
  for(const [i,line] of input.value.trim().split(/\r?\n/).entries()){
   if(!line.trim())continue
   const cells=line.trim().split(/[,;，\t]/.test(line)?/[,;，\t]/:/\s+/).map(v=>v.trim().replace(/^"(.*)"$/,'$1'))
   if(i===0&&/^(time|t\b|时间)/i.test(cells[0])){
    const m=cells[0].toLowerCase().replace(/[µμ]/,'u').match(/(?:^time|^t|时间)[_ (\[]+(ms|us|ns|s)\b/)
    if(m&&m[1]!==val3('unit37'))throw Error('时间表头与选择的单位不一致')
    if(cells.slice(1).some(v=>/(mw|kw|uw|μw)\b/i.test(v)))throw Error('请先将功率换算至 W')
    continue
   }
   if(cells.length<2||cells.length>4||cells.some(v=>!v||!Number.isFinite(Number(v))))throw Error('请检查第 '+(i+1)+' 行数字和分隔符')
   const row=cells.map(Number);row[0]*=scale;rows.push(row)
  }
  return rows
 }
 // Preserve extrema for display. CSV keeps every adaptive output point.
 function series(trace,j){
  const pts=[],n=Math.ceil(trace.length/700)
  for(let i=0;i<trace.length;i+=n){
   const b=trace.slice(i,i+n)
   let low=0,high=0
   b.forEach((v,k)=>{if(v[j]<b[low][j])low=k;if(v[j]>b[high][j])high=k})
   for(const k of [...new Set([0,low,high,b.length-1])].sort((a,b)=>a-b))pts.push([b[k][0]*1000,b[k][j]])
  }
  return pts
 }
 $('#run37').onclick=async()=>{
  clear();const id=serial
  try{
   const o={version:s.version,wave:parse(),network:val3('net36'),jc:num3('et_jc'),tc:num3('et_tc'),limit:num3('et_limit'),interp:val3('interp37'),repeat:num3('reps37'),alpha:num3('alpha37'),beta:num3('beta37'),confirm:$('#confirm36').checked}
   if(o.network==='manual')o.rc=val3('rc36').trim().split(/\n/).map(row=>row.trim().split(/[,，\s]+/).map(Number))
   res.textContent='正在积分…'
   const a=await api(url,apply38(o,s))
   if(!res.isConnected||id!==serial)return
   const cards=[['峰值结温',a.peak,' °C'],['峰值时刻',a.peakTime*1000,' ms'],['最终结温',a.final,' °C'],['累计耗散',a.energy*1000,' mJ']]
   res.innerHTML=`<div class="cards34">${cards.map(([k,v,u])=>`<div>${k}<strong>${F(v)}${u}</strong></div>`).join('')}</div>
   ${a.warnings.map(x=>`<p class="issue34 attention34">${esc(x)}</p>`).join('')}
   <p>平均功率 ${F(a.mean)} W　结温裕量 ${F(a.limit-a.peak)} K　输出 ${a.trace.length} 点 · ${o.wave[0].length===2?'已知功率，无重复温度修正':'启用分项温度反馈'}</p>
   <div class="plots34">${[1,2].map(j=>graph34([{color:j===1?'#cc781a':'#00796c',points:series(a.trace,j)}],'时间 / ms',j===1?'实际管耗 / W':'结温 / °C',null,j===2)).join('')}</div>
   <p>固定${s.boundary==='JA'?'环境温度':'壳温'}，未模拟散热器动态。峰值取自自适应积分点。阶跃边界可有两个同时间输出，分别为跳变前后。</p>`
   out.disabled=false;out.onclick=()=>download3(device.name+'-transient-'+s.boundary,['time_s,power_W,Tj_C'.split(','),...a.trace])
  }catch(e){if(id===serial)error(e)}
 }
}

