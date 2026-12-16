const {simulate}=require('./headless.cjs'),{compile,fields,samples}=require('./policy.js');
const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs');
const header=fs.readFileSync(path.join(__dirname,'whoop.h'),'utf8');
assert.deepEqual(header.split('typedef struct {')[1].split('}')[0].replace(/\bint\s/g,'').split(/[,;\s]+/).filter(Boolean),fields);
for(const attack of ['globalThis','eval(1)','1/0','constructor','__proto__','s.x','1; throw','0x50','Math.floor(3)']){
  assert.throws(()=>compile(samples['Out and back'].replace('400',attack))({time_ms:0,odom_x:0,odom_z:0}));
}
(async()=>{
  const base=await simulate(),slow=await simulate({source:samples['Out and back'].replace('400','250')});
  assert(base.report.maxZ>2.9&&base.report.maxZ<3.1&&Math.abs(base.report.endZ)<.05);
  assert(slow.report.maxZ<2.7);
  const fault=await simulate({inject:i=>({faults:{freeze:i>=400&&i<490}})});
  assert(fault.report.events.some(e=>e.tick===406&&e.age===110&&/expired/.test(e.event)));
  assert(Math.abs(fault.report.endZ)<.05);
  const crossing=await simulate({name:'Stop before crossing'});
  assert(crossing.report.maxZ<5.5&&crossing.report.maxZ>5&&crossing.report.closestPedestrian>1&&crossing.report.contacts===0);
  const pad=await simulate({name:'Hold the pad',mode:'quiet',inject:i=>({wind:1,faults:{texture:i>=400&&i<500},...(i===450?{right:1}:{})})});
  assert(pad.report.events.some(e=>e.tick===400&&e.event.includes('invalid')));
  const power=await simulate({mode:'quiet',inject:i=>({assist:i>=1000,faults:{aiOff:i<500}})});
  assert(power.report.meanSyntheticWatts.off<power.report.meanSyntheticWatts.idle);
  for (const {report,tape} of [base,slow,fault,crossing,pad,power]){
    const again=await simulate({...tape.config,inputs:tape.inputs});
    assert.equal(report.hash,again.report.hash);console.log(JSON.stringify(report));
  }
  for(const f of ['radio','corrupt','replay','brownout','video','range','restart','glare','battery']){
    const r=await simulate({steps:101,inject:i=>({faults:{[f]:i>=20&&i<50}})});
    assert(r.report.events.some(e=>e.tick===20&&e.event.startsWith(['radio','battery'].includes(f)?'failsafe':'pilot')));
    assert(r.report.events.some(e=>e.tick>=50&&e.event.startsWith('assist')));
    console.log(f,JSON.stringify(r.report.events));
  }
  if(process.argv.length>2){
    let reference;
    for(const command of [[process.argv[2]],[process.argv[3]],['python3','-I',path.join(__dirname,'example.py')]]){
      const {report}=await simulate({command});assert(!report.error,report.error);
      reference??=report.hash;assert.equal(report.hash,reference);console.log('SDK',command[0],report.hash);
    }
    for(const code of ['input();import time;time.sleep(10)','input();import sys;sys.stdout.buffer.write(bytes([177,32,48,32,48,32,57,53,10]));sys.stdout.flush()', 'input();print("bad",flush=True)','input();print("X"*150,flush=True)']){
      const r=await simulate({steps:100,command:['python3','-I','-c',code]});
      assert(r.report.error&&r.report.events.every(e=>!e.event.startsWith('assist')));
      console.log('contained',r.report.error);
    }
  }
  console.log('PASS',process.version,process.platform,process.arch,process.resourceUsage());
})().catch(e=>{console.error(e);process.exit(1)});
