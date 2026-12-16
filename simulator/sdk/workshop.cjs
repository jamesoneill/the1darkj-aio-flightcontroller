// Offline, no input file execution. Replays use data only.
'use strict';
const path=require('node:path');
const fs=require('node:fs');
const crypto=require('node:crypto');
const assert=require('node:assert/strict');
const {simulate}=require('./headless.cjs');
const {samples}=require('./policy.js');
const store=process.argv[2];
if(!store)throw Error('Choose a new folder for replays and report');
fs.mkdirSync(store);
const cases=[
 ['normal',{}],
 ['slow',{source:samples['Out and back'].replace('400','250')}],
 ['crossing',{name:'Stop before crossing'}],
 ['pad',{name:'Hold the pad',mode:'quiet',inject:i=>({wind:1,faults:{texture:i>=400&&i<500},...(i===450?{right:1}:{})})}],
 ['frozen',{inject:i=>({faults:{freeze:i>=400&&i<490}})}],
 ['takeover',{inject:i=>({assist:i<400,...(i>=400&&i<425?{right:0.2}:{})})}],
 ['permission',{inject:i=>({assist:i<400||i>=491})}],
 ...['video','camera','radio','range','replay','brownout','aiOff','restart','battery','glare','corrupt'].map(f=>
 [f,{inject:i=>({faults:{[f]:i>=400&&i<490}})}])
];
async function run(){
 const measurements=[];
 for(const [id,cfg] of cases){
   const {report:r,tape:t}=await simulate(cfg);
   const bytes=JSON.stringify(t);
   const restored=JSON.parse(bytes);
   const {report:again}=await simulate({...restored.config,inputs:restored.inputs});
   assert.equal(again.hash,r.hash,id);
   assert.equal(r.engine,'wasm');
   assert.equal(r.error,null);
   assert.equal(r.contacts,0,id);
   if(id==='crossing')assert(r.maxZ<5.5&&r.closestPedestrian>1);
   if(id==='pad')assert(r.events.some(e=>e.tick===450&&e.event==='pilot · pilot override'));
   if(id==='takeover')assert(r.events.filter(e=>e.tick>=400).every(e=>e.event.startsWith('pilot')));
   if(!['normal','slow','crossing'].includes(id)){
     const loss=r.events.find(e=>e.tick>=400);
     const expected=['radio','battery'].includes(id)?'failsafe':'pilot';
     assert.equal(loss.tick,id==='frozen'?406:400,id);
     assert(loss.event.startsWith(expected),id+': '+loss.event);
     if(id==='frozen')assert.equal(loss.age,110);
     if(id!=='takeover'){
       const recovery=r.events.find(e=>e.tick>loss.tick&&e.event.startsWith('assist'));
       assert.equal(recovery.tick,['permission','range','glare'].includes(id)?495:id==='pad'?505:490,id);
     }
   }
   fs.writeFileSync(path.join(store,id+'.json'),bytes);
   measurements.push({id,replay_sha256:crypto.createHash('sha256').update(bytes).digest('hex'),...r});
   console.log(id,'PASS',r.hash.slice(0,12),r.events.length,'changes');
 }
 assert(measurements[0].maxZ>measurements[1].maxZ+.5);
 fs.writeFileSync(path.join(store,'report.json'),JSON.stringify({
   format:'nuron.workshop.1',synthetic:true,hardware:false,profiles:measurements
 },null,2)+'\n');
}
run().catch(e=>{console.error(e);process.exitCode=1});
