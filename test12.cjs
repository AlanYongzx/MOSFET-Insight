const P=require('./static/physics.js'),assert=require('node:assert/strict')
const docs=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
const answers=docs.map(({doc,series})=>{
 const s=P.sources(doc,series), heats=[],sweeps=[]
 const h={mode:'ambient',rms:8,ref:40,other:1,jc:s.theta,cs:.3,sa:4,model:0}
 for(let model=0;model<s.thermal.length;model++){
  for(const mode of ['ambient','case','fixed']){
   const o={...h,model,mode,ref:mode==='fixed'?125:mode==='case'?70:40}
   const r=P.heat(s,o)
   heats.push({o,r,curve:s.thermal[model].s.note,base:s.thermal[model].r25})
  }
 }
 assert.throws(()=>P.heat(s,{...h,rms:5000}),/结温/)
 assert.throws(()=>P.heat(s,{...h,ref:-100}),/越出/)
 assert.throws(()=>P.heat(s,{...h,rms:null}))
 const synthetic={...s,thermal:[{r25:25,s:{points:[[0,0],[175,175]]}}]}
 assert.throws(()=>P.heat(synthetic,{...h,rms:Math.sqrt(990),mode:'case',jc:1,ref:1,other:0}),/未收敛/)
 const o={source:0,bus:s.rating>=500?400:24,dead:150,reserve:20,current:2,slope:0,parallel:1,cp:30,fill:'strict'}
 for(let source=0;source<s.charges.length;source++){
  const incomplete=s.charges[source].s.base>0
  for(const fill of incomplete?['strict','known','estimate']:['strict']){
   for(const slope of [0,-1,2]){
    const cfg={...o,source,fill,low:12,slope,parallel:slope===0?1:2}
    const {sweep,...r}=P.zvs(s,cfg)
    assert.equal(Boolean(r.partial),incomplete&&fill==='strict')
    if(r.partial)assert.notEqual(r.status,'达到模型电荷要求')
    sweeps.push({cfg,r})
   }
  }
 }
 for(const v of [{bus:s.rating},{reserve:o.dead},{parallel:1.5},{bus:s.charges[0].s.points.at(-1)[0]+1},{source:'manual',manual:0}])assert.throws(()=>P.zvs(s,{...o,...v}))
 assert(P.zvs(s,{...o,current:-1}).reverse)
 assert(P.zvs(s,{...o,slope:-20}).reverse)
 assert.equal(P.zvs(s,{...o,current:0}).tc,null)
 const m=P.zvs(s,{...o,source:'manual',manual:100,cp:0})
 assert.equal(m.requested,120);assert.equal(m.slack,30)
 return {name:doc.name,heats,sweeps}
})
process.stdout.write(JSON.stringify(answers))

