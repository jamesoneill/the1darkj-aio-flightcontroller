// Pure expression evaluator. No eval, functions, imports, assignment loops or property access.
(function(root){
'use strict';
const fields='time_ms range_mm flow_vx flow_vy flow_valid range_valid odom_x odom_z gnss_x gnss_z gnss_valid yaw_mrad pitch_mrad roll_mrad battery_mv rc assist camera_valid camera_ms pilot_video accel_x accel_y accel_z gyro_x gyro_y gyro_z range_ms flow_ms gnss_ms'.split(' ');
const binary=new Map([
 ['<',(x,y)=>+(x<y)],['>',(x,y)=>+(x>y)],['+',(x,y)=>x+y],['-',(x,y)=>x-y],
 ['*',(x,y)=>x*y],['/',(x,y)=>x/y]
]);
const priority={'<':1,'>':1,'+':2,'-':2,'*':3,'/':3};
function compile(source){
  if(typeof source!=='string'||source.length>2048)throw Error('Use at most 2048 characters');
  const scope=new Map(fields.map(k=>[k,s=>Number(s[k])]));
  const rows=[];
  for(const [line,text] of source.split('\n').entries()){
    const body=text.split('#')[0].trim();
    if(!body)continue;
    const tokens=body.match(/[a-z_][a-z_0-9]*|(?:\d+\.?\d*|\.\d+)|\S/g);
    let i=0;
    function fail(s){throw Error('Line '+(line+1)+' · '+s)}
    function need(k){if(tokens[i++]!==k)fail('Expected '+k)}
    const name=tokens[i++];
    if(!/^[a-z][a-z0-9_]*$/.test(name)||scope.has(name)||['clamp','choose','abs'].includes(name))fail('Invalid or repeated name');
    need('=');
    function expr(p=0){
      const t=tokens[i++]; let f;
      if(t==='('){f=expr();need(')')}
      else if(t==='-'){const a=expr(4); f=s=>-a(s)}
      else if(t==='clamp'||t==='choose'||t==='abs'){
        need('(');const a=expr();
        if(t==='abs'){f=s=>Math.abs(a(s))}
        else {need(',');const b=expr();need(',');const c=expr();
          f=t==='choose'?s=>a(s)?b(s):c(s):s=>Math.max(b(s),Math.min(c(s),a(s)))}
        need(')');
      }else if(scope.has(t))f=scope.get(t);
      else if(Number.isFinite(Number(t))) f=()=>Number(t);
      else fail('Unknown value '+String(t));
      while(binary.has(tokens[i])&&priority[tokens[i]]>=p){
        const op=tokens[i++],apply=binary.get(op),left=f,right=expr(priority[op]+1);
        f=s=>apply(left(s),right(s));
      }
      return f;
    }
    const value=expr(); if(i!==tokens.length)fail('Unexpected '+tokens[i]);
    rows.push([name,value]);scope.set(name,s=>s[name]);
  }
  const keys=['vx','vy','yaw','confidence'];
  for(const k of keys)if(!scope.has(k))throw Error('Missing '+k);
  return sensors=>{
    const ctx=Object.assign(Object.create(null),sensors);
    for(const [k,f] of rows) {
      ctx[k]=f(ctx); if(!Number.isFinite(ctx[k]))throw Error('Non-finite '+k);
    }
    return Object.fromEntries(keys.map(k=>[k,Math.round(ctx[k])]));
  };
}
const samples={
 'Out and back':`# Millimetres · 20 Hz
speed = 400
goal = choose(time_ms < 10000, 3000, 0)
error = goal - odom_z

vx = clamp(error * 1.25, -speed, speed)
vy = clamp(-odom_x, -200, 200)
yaw = 0
confidence = 95`,
 'Hold the pad':`# Correct drift from the launch pad
vx = clamp(-odom_z, -300, 300)
vy = clamp(-odom_x, -300, 300)
yaw = 0
confidence = 95`,
 'Stop before crossing':`# Known stop point, no person detector
vx = clamp(5200 - odom_z, -200, 420)
vy = clamp(-odom_x, -200, 200)
yaw = 0
confidence = 95`
};
root.Policy={compile,fields,samples};
if(typeof module!=='undefined')module.exports=root.Policy;
})(globalThis);
