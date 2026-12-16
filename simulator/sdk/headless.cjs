// Local-only Node runner. A subprocess is fault containment for trusted code, not a security sandbox.
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const {spawn}=require('node:child_process');
const dir=process.env.WHOOP_CORE||path.resolve(__dirname,'../core');
require(path.resolve(dir,'receiver.js'));
const {Sim}=require(path.resolve(dir,'flight.js'));
const {compile,fields,samples}=require('./policy.js');
const context=vm.createContext({});
for(const file of ['renderer','buildings','street','actors','world'])
  vm.runInContext(fs.readFileSync(path.join(__dirname,'../scene',file+'.js'),'utf8'),context);
const world=vm.runInContext('makeStreet()',context);
const digest=o=>crypto.createHash('sha256').update(JSON.stringify(o)).digest('hex');
function childPolicy(command){
  if(process.platform!=='linux')throw Error('Use Linux or WSL2 with prlimit');
  const p=spawn('/usr/bin/prlimit',['--as=134217728','--cpu=4','--fsize=1048576','--nofile=32','--core=0','--',...command],{
    detached:true,stdio:['pipe','pipe','inherit'],env:{PATH:'/usr/bin:/bin',LANG:'C'}});
  let fail,waiting=null,timer,buf='';
  function stop(reason){
    if(!fail)fail=reason;
    clearTimeout(timer);
    if(p.pid)try{process.kill(-p.pid,'SIGKILL')}catch{}
    if(waiting){waiting(null);waiting=null}
  }
  p.on('error',e=>stop(e.message));
  p.on('exit',code=>stop('exit '+code));p.stdin.on('error',()=>stop('broken pipe'));
  p.stdout.on('data',chunk=>{
    if(!waiting||chunk.length>96||(buf+=chunk.toString('latin1')).length>96)return stop('oversize or unsolicited');
    if(!buf.includes('\n'))return;
    if(!/^-?\d{1,6}( -?\d{1,6}){3}\n$/.test(buf)||buf.indexOf('\n')!==buf.length-1)return stop('bad reply');
    const [vx,vy,yaw,confidence]=buf.trim().split(' ').map(Number);
    clearTimeout(timer);waiting({vx,vy,yaw,confidence});waiting=null;buf='';
  });
  return {
    close:()=>stop('closed'),error:()=>fail,
    read:s=>new Promise(resolve=>{
      if(fail)return resolve(null);
      waiting=resolve;
      timer=setTimeout(()=>stop('policy timeout'),s.time_ms===0?400:45);
      p.stdin.write(fields.map(k=>Number(s[k])).join(' ')+'\n');
    })
  };
}
async function simulate({name='Out and back',source=samples[name],seed=42,profile='estimated',mode='street',command,inputs,trace=false,steps=2200,inject=()=>({})}={}){
  const sim=new Sim({seed,profile}),policy=compile(source);
  if(sim.engine!=='wasm')throw Error('Real receiver required');
  const external=command?childPolicy(command):null;
  const tape={format:'whoop.inputs.1',config:{seed,profile,mode},inputs:[]};
  const states=[],events=[],power={};let maxZ=0,peak=0,prev='',maxAccel=0;
  try{
    for(let i=0;i<(inputs?.length??steps);i++){
      const x=inputs?inputs[i]:{assist:true,...inject(i)};
      if(!inputs&&x.assist&&i%5===0){
        const obs=sim.sensors(),output=external?await external.read(obs):policy(obs);
        if(output)x.advice=output;
      }
      if(external?.error())x.assist=false;
      const s=sim.advance(x,world.at(sim.state.t,mode));
      tape.inputs.push(x);
      maxZ=Math.max(maxZ,s.z);peak=Math.max(peak,Math.hypot(s.vx,s.vz));maxAccel=Math.max(maxAccel,s.acceleration);
      const k=x.faults?.aiOff?'off':s.accepted?'active':'idle';
      const p=power[k]??={count:0,sum:0};p.count++;p.sum+=s.power;
      const key=s.source+' · '+(s.accepted?'accepted':s.reason);
      if(key!==prev){events.push({tick:i,age:s.ageMs,event:key});prev=key}
      states.push([s.x,s.y,s.z,s.pitch,s.yaw,s.roll,s.voltage,s.source,s.reason,s.contacts,s.pilotVideo]);
      if(s.reason==='receiver mismatch')throw Error('C receiver mismatch');
    }
    const s=sim.state;
    return {tape,...(trace?{states}:{}),report:{name,engine:sim.engine,seed,mode,steps:states.length,hash:digest(states),maxZ,endZ:s.z,
      peak,closestPedestrian:Number.isFinite(s.minPedestrian)?s.minPedestrian:null,contacts:s.contacts,maxAccel,
      changes:s.controlChanges,energyWh:s.energyWh,meanSyntheticWatts:Object.fromEntries(Object.entries(power).map(([k,p])=>[k,p.sum/p.count])),
      events,error:external?.error()||null}};
  }finally{external?.close()}
}
module.exports={simulate,world};
if(require.main===module)(async()=>{
  const [out,mode,...args]=process.argv.slice(2);
  if(!out||!['--trusted','--policy','--example'].includes(mode) || !args.length)throw Error('Usage: node sdk/headless.cjs out.json --example "Out and back" | --policy file | --trusted executable [args]');
  const spec=mode==='--trusted'?{command:args}:mode==='--example'?{name:args[0]}:{source:fs.readFileSync(args[0],'utf8')};
  const {tape,report}=await simulate(spec);
  fs.writeFileSync(out,JSON.stringify(tape));console.log(JSON.stringify(report,null,2));if(report.error)process.exitCode=2;
})().catch(e=>{console.error(e.message);process.exitCode=1});
