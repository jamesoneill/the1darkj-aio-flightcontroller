'use strict';
// Offline Node + native GCC. Everything is local, and all builds stay in a temp directory.
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const {execFileSync}=require('node:child_process');
const {Sim,Receiver,NativeReceiver,WIRE,crc16,encode,EST}=require('./flight.js');
const fallback=new Sim();
assert(Math.abs(EST.armXY_m*Math.sqrt(8)-.1)<1e-12);
assert(EST.hullRadius_m>=Math.hypot(EST.armXY_m,EST.armXY_m)+EST.propDiameter_m/2+.003);
assert.equal(fallback.engine,'javascript');
require('./receiver.js');
const safe=63;
const suggestion=(vx=400,vy=0,yaw=0,confidence=95)=>({vx,vy,yaw,confidence});
const on={assist:true,advice:suggestion()};
const hash=data=>crypto.createHash('sha256').update(data).digest('hex');
const embedded=fs.readFileSync(path.join(__dirname,'receiver.js'),'utf8');
const sources=['../../firmware/ai_link.c','../../firmware/ai_link.h','port.c','freestanding/string.h']
    .map(f=>fs.readFileSync(path.join(__dirname,f)));
assert(embedded.includes('input sha256 '+hash(Buffer.concat(sources))), 'Stale embedded C receiver');
assert(embedded.includes('wasm sha256 '+hash(Buffer.from(globalThis.WhoopReceiverBase64,'base64'))));
for(const [key,value] of Object.entries(WIRE)){
  const text=sources[1].toString().split('\n').find(s=>s.startsWith('#define AI_LINK_'+key+' '));
  assert.equal(parseInt(text.trim().split(/\s+/)[2]),value,key);
}
assert.equal(crc16(Buffer.from('123456789')),0x29b1);
assert.throws(()=>new Sim({profile:'measured'}));
assert.equal(EST.propDiameter_m,0.0381); assert.equal(EST.parallel,2);
assert.equal(new Sim().engine,'wasm');

function compareReceivers() {
  const native=new NativeReceiver(), mirror=new Receiver();
  const lines=[], expected=[];
  function check(us,raw=null,mask=safe) {
    const a=native.check(us,mask,raw);
    assert(!native.failed,'Wasm disagreed with JS');
    assert.deepEqual(a,mirror.check(us,mask,raw));
    const hex=raw===null?'-':Buffer.from(raw).toString('hex')||'x';
    lines.push([us,mask,hex].join(' '));
    expected.push([+!!a,native.sequence??-1,a?.vx??0,a?.vy??0,a?.yaw??0,a?.confidence??0].join(' '));
    return !!a;
  }
  const base=4294967295-59999;
  assert(check(base,encode(suggestion(-500,500,-500,60),65535,base)));
  assert(check(40000));                            // exactly 100,000 us
  assert(!check(40001));                           // 100,001 us
  assert(!check(40000));                           // no revival
  assert(check(50000,encode(suggestion(),0,50000))); // sequence wraps
  assert(!check(50000,encode(suggestion(),0,50000)));
  assert(!check(50000,encode(suggestion(),32768,50000)));
  assert(!check(50000,encode(suggestion(),1,50001)));
  assert(check(50000,encode(suggestion(),32767,50000)));
  let seq=32768;
  for(let bit=0;bit<7;bit++){
    const raw=encode(suggestion(),seq++,50000);
    assert(check(50000,raw));
    assert(!check(50000,null,safe^(1<<bit)));
    assert(!check(50000)); assert(!check(50000,raw));
    assert(!check(50000,encode(suggestion(),seq++,50000),safe^(1<<bit)));
  }
  for(const key of ['vx','vy','yaw','confidence']){
    const values=key==='confidence'?[0,59,60,61,100,101,255]:[-32768,-501,-500,-499,0,499,500,501,32767];
    for(const n of values){
      const want=key==='confidence'?n>=60&&n<=100:Math.abs(n)<=500;
      assert.equal(check(60000,encode({...suggestion(),[key]:n},seq++,60000)),want);
    }
  }
  for (let bit=0;bit<160;bit++) {
    const raw=encode(suggestion(),seq++,60000);
    raw[bit>>3]^=1<<(bit&7);
    assert(!check(60000,raw));
  }
  for (const key of [0,1,2,3,10]){
    const raw=encode(suggestion(),seq++,60000); raw[key]^=4;
    new DataView(raw.buffer).setUint16(18,crc16(raw,18),true);
    assert(!check(60000,raw));
  }
  let seed=452;
  const rand=n=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)>>>8)%n;
  for(let i=0;i<5000;i++){
    const us=70000+i*8000,mode=rand(10);
    const a=suggestion(rand(1001)-500,rand(1001)-500,rand(1001)-500,rand(41)+60);
    let raw=encode(a,seq++&65535,us-rand(120000)>>>0);
    if(mode<2)raw=null;
    else if(mode===2)raw=Uint8Array.from({length:rand(54)},()=>rand(256));
    else if(mode===3)raw[rand(20)]^=1<<rand(8);
    else if(mode===4)raw=encode(a,native.sequence??0,us);
    check(us,raw,mode===5?rand(128):safe);
  }
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'whoop-'));
  try {
    const exe=path.join(temp,'oracle');
    execFileSync(process.env.CC||'gcc',['-std=c11','-Wall','-Wextra','-Werror','-pedantic','-O2',
      '-DHOST_ORACLE','-I../../firmware','port.c','../../firmware/ai_link.c','-o',exe],{cwd:__dirname});
    const got=execFileSync(exe,[],{input:lines.join('\n')+'\n',encoding:'utf8'}).trim().split('\n');
    assert.equal(got.length,expected.length);
    got.forEach((row,i)=>assert.equal(row,expected[i],lines[i]));
  } finally {fs.rmSync(temp,{recursive:true,force:true});}
  console.log('PASS GCC / Wasm / JS receiver parity',lines.length,'steps, age boundaries, wrap, safety and malformed frames');
}

function faults() {
  for(const [name,source,reason] of [
    ['corrupt','pilot','checksum'],['replay','pilot','replay'],['texture','pilot','flow invalid'],
    ['range','pilot','range invalid'],['radio','failsafe','radio lost'],['battery','failsafe','battery low'],
    ['failsafe','failsafe','FC failsafe'],['brownout','pilot','AI power off'],['aiOff','pilot','AI power off'],
    ['restart','pilot','AI power off'],['video','pilot','AI video lost'],['camera','pilot','AI video lost'],
    ['glare','pilot','AI video lost']]){
    const sim=new Sim();
    assert(sim.advance(on).accepted);
    const s=sim.advance({...on,faults:{[name]:true}});
    assert.equal(s.source,source); assert.equal(s.reason,reason);
    assert.equal(s.pilotVideo,name!=='camera'); assert(!s.accepted); assert.equal(s.suggestion,null);
    console.log('PASS fault at t=10ms expected',source,reason,'actual',s.source,s.reason,'at',sim.lastInput.us,'us, pilot video',s.pilotVideo);
    for(let i=0;i<6;i++)assert(!sim.advance({assist:true}).accepted);
    assert(sim.advance(on).accepted,'fresh recovery '+name);
  }
  const sim=new Sim();
  assert(sim.advance(on).accepted);
  for(let i=1;i<=11;i++) {
    const s=sim.advance({...on,faults:{freeze:true}});
    assert.equal(s.ageMs,i*10);
    assert.equal(s.accepted,i<=10);assert(s.pilotVideo);
  }
  assert.equal(sim.state.reason,'expired');
  assert(sim.state.vz>0,'revoking assistance cannot erase momentum');
  console.log('PASS freeze expected reject first poll after 100000 us, actual',sim.lastInput.us,'us, residual m/s',sim.state.vz);
  assert(sim.advance(on).accepted);
  assert(!sim.advance({...on,assist:false}).accepted);
  assert(!sim.advance({assist:true}).accepted);
  assert(!sim.advance({...on,armed:false}).accepted);
  assert(!sim.advance({...on,adviceTimeMs:0}).accepted);
  assert(!sim.advance({...on,adviceTimeMs:9999}).accepted);
  for(const v of [Infinity,NaN,65536,1.5,'400',null,{},true])
    assert(!sim.advance({...on,advice:suggestion(v)}).accepted);
  for(const bad of [null,[],0,'bad',...[{armed:0},{armed:null},{assist:'yes'},{faults:{radio:0}},
    ...['up','turn','forward','right'].flatMap(k=>[NaN,'?',false,null,1.2,-2,Infinity,undefined].map(v=>({[k]:v})))
    ].map(p=>({...on,...p}))]){
    assert(sim.advance(on).accepted);
    const s=sim.advance(bad);
    assert(!s.accepted);assert.equal(s.source,'failsafe');assert.equal(s.reason,'invalid pilot sample');
    assert(!sim.advance({assist:true}).accepted);
  }
  console.log('PASS malformed pilot inputs revoke authority with no silent reactivation');
  for(const axis of ['forward','right','up','turn']){
    assert(sim.advance(on).accepted); assert.equal(sim.advance({...on,[axis]:.01}).reason,'pilot override');
    assert(!sim.advance({assist:true}).accepted);
  }
  assert(sim.advance(on).accepted);
  sim.reset();
  assert.equal(sim.state.seq,null);assert.equal(sim.lastInput,null);
  assert(!sim.advance({assist:true}).accepted);
  console.log('PASS assist toggle, disarm, delayed responses, invalid policy output, pilot override, reset');
}

// Replay the handover's fault schedule at 20 Hz while polling and integrating at 100 Hz.
function exercise(inject,feedback,speed=400,seed=29) {
  const sim=new Sim({seed});
  let fwd=0,back=0,peak=0,cleared=0; const stream=crypto.createHash('sha256');
  for(let i=0;i<=1700;i++) {
    const a=sim.sensors(), ms=a.time_ms;
    const pause=inject&&ms>=5000&&ms<5450;
    const faults=inject?{corrupt:ms===1000,replay:ms===2000,freeze:ms>=3000&&ms<=3250}:{};
    const assist=!pause&&ms<17000;
    let advice;
    if(i%5===0&&assist&&!(inject&&ms===5450)){
      const goal=ms<8500?3000:0;
      const open=ms<7500?speed:ms>=8500&&ms<16000?-speed:0;
      const closed=Math.round(Math.max(-speed,Math.min(speed,2*(goal-a.odom_z))));
      advice=suggestion(feedback?closed:open);
      if(inject&&ms===6000)advice.vx=501;
      if(inject&&ms===6500)advice.confidence=59;
    }
    const s=sim.advance({assist,advice,faults});
    peak=Math.max(peak,s.z);
    if(i%5===0){
      const v=s.suggestion?.vx??0;
      fwd+=Math.max(0,v)*.05; back+=Math.max(0,-v)*.05;
      cleared+=+!s.accepted;
    }
    stream.update(JSON.stringify([s,a]));
  }
  return {fwd,back,peak,cleared,end:sim.state.z,sha256:stream.digest('hex')};
}
function trajectory(){
  const plain=exercise(false,false), reduced=exercise(false,false,200);
  const broken=exercise(true,false),closed=exercise(true,true);
  assert.equal(plain.cleared,1);assert.equal(plain.fwd,3000);assert.equal(plain.back,3000);
  assert.equal(broken.cleared,19);assert.equal(broken.fwd,2640);assert.equal(broken.back,3000);
  assert(reduced.peak<plain.peak*.6);
  assert(Math.abs(broken.end)>.2);
  assert(Math.abs(closed.end)<.08);
  assert.deepEqual(exercise(true,true),closed);
  assert.notEqual(exercise(true,true,400,12).sha256,closed.sha256);
  console.log('PASS 341 samples, open-loop active integrals mm and actual motion m',JSON.stringify({plain,reduced,broken,closed}));
}

function plant(){
  const sim=new Sim();
  const a=sim.sensors();a.range_mm=0;
  assert(sim.sensors().range_mm>0);assert(!('x' in a));assert(!('z' in a));
  const s=sim.advance({});
  assert(s.voltage<EST.full_V&&s.current>0&&s.soc<1);
  assert(Math.abs((1-s.soc)*EST.parallel*EST.cellCapacity_Ah-s.current*sim.dt/3600)<1e-14);
  const oldW=s.power;
  sim.advance({faults:{aiOff:true}}); assert(s.power<oldW);
  assert.equal(sim.sensors().flow_ms,20);assert.equal(sim.sensors().range_ms,0);
  sim.advance({faults:{gnss:true}});assert(!sim.sensors().gnss_valid);
  sim.reset();
  for(let i=0;i<80;i++)sim.advance({forward:1,right:1,up:1,turn:.1});
  assert(sim.state.x>.1&&sim.state.z>.1&&sim.state.y>2&&sim.state.yaw>0);
  assert(new Set(sim.state.motors).size>1);
  for(let i=0;i<200;i++)sim.advance({up:1});
  assert(!sim.sensors().range_valid);assert(!sim.sensors().flow_valid);
  const wall=[{x:0,y:1,z:2,w:5,h:4,d:.2,type:'wall'}];
  sim.reset();
  for(let i=0;i<130;i++)sim.advance({forward:1},wall);
  assert(sim.state.contacts>0);assert(sim.state.z<=1.9-EST.hullRadius_m+1e-9);
  sim.reset();
  for(let i=0;i<500;i++)sim.advance({faults:{radio:true}});
  assert.equal(sim.state.collision,'ground');assert.equal(sim.state.y,EST.hullRadius_m);
  sim.reset();
  for(let i=0;i<500;i++){
    const a=sim.sensors();
    const vy=Math.round(Math.max(-400,Math.min(400,-2*a.odom_x)));
    sim.advance({wind:2,assist:true,advice:suggestion(0,vy)});
  }
  assert(Math.abs(sim.state.x)<.15);
  console.log('PASS virtual pad with 2 m/s crosswind, error m',sim.state.x);
  assert.equal(sim.advance({...on,faults:{texture:true}}).source,'pilot');
  const x=sim.state.x;
  for(let i=0;i<100;i++)sim.advance({...on,right:1,faults:{texture:true}});
  assert(sim.state.x>x+1);
  console.log('PASS manual control after texture loss, walls/ground, multi-rate sensors, IMU, load and 1S2P sag');
}
compareReceivers();faults();trajectory();plant();
