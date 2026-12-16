'use strict';
const $=id=>document.getElementById(id), all=q=>Array.from(document.querySelectorAll(q));
const txt=(id,value)=>$(id).textContent=value;
const canvas=$('scene'),ctx=$('overlay').getContext('2d'),plot=$('trace').getContext('2d');
const world=makeStreet(),moving=new Mesh();
let render;
try{render=new Renderer(canvas,world.g)}
catch(e){$('error').hidden=false;txt('error','3D requires WebGL. Enable browser graphics acceleration. '+e.message)}
const keys=new Set(), buttons={freeze:'Freeze AI',texture:'No texture',radio:'Radio loss',brownout:'Brownout',corrupt:'Bad CRC',replay:'Old packet',range:'No range',video:'AI video',gnss:'No GNSS',glare:'Glare',battery:'Low power',restart:'AI reset',aiOff:'AI off',camera:'Camera loss'};
let powerStats={},lastImage=null,lastSample=-1;
let sim,config,paused=false,running=false,fn,record,replay,view=0,last='',faults={},history=[],packet='',elapsed=0,events=0;
const clock=t=>[Math.floor(t/60),Math.floor(t%60)].map(v=>String(v).padStart(2,'0')).join(':')+'.'+String(Math.round(t*100)%100).padStart(2,'0');
const log=message=>{
  const div=document.createElement('div'),time=document.createElement('span');
  time.textContent=clock(sim.state.t)+'  ';div.append(time,document.createTextNode(message));
  $('log').prepend(div);txt('count',++events+' EVENTS');
  if($('log').children.length>100)$('log').lastChild.remove();
};
function pause(p){paused=p;txt('pause',p?'▶  Play':'Ⅱ  Pause');elapsed=0}
function updateFaults(){
  for(const b of all('#faults button')){
    const on=!!faults[b.dataset.fault];
    b.classList.toggle('on',on);b.setAttribute('aria-pressed',String(on));
  }
}
function reset(tape=null){
  keys.clear();faults={};updateFaults();
  config=tape?.config||{mode:$('mode').value,profile:$('profile').value,seed:Number($('seed').value)>>>0};
  for(const k of ['mode','seed','profile'])$(k).value=config[k];
  sim=new WhoopCore.Sim(config);
  txt('engine',sim.engine==='wasm'?'●  LOCAL  /  C RECEIVER':'JS FALLBACK');
  record={format:'whoop.inputs.1',config,inputs:[]};replay=tape;running=false;
  powerStats={};lastImage=null;lastSample=-1;
  history=[];packet='';last='';events=0;$('log').replaceChildren();
  log(tape?'Input replay':'Pilot ready · seed '+config.seed);
  pause(false);txt('message',tape?'Playing recorded inputs only.':'Edit the speed, then compile to enable assist.');
}
function pilot(){
  if(replay)log('Replay interrupted');
  running=false;replay=null;keys.clear();
  txt('message','Manual control. Compile to start a new assisted run.');
}
function pick(){
  $('code').value=Policy.samples[$('example').value];
  if($('example').selectedIndex===1)$('mode').value='quiet';else $('mode').value='street';
  reset();
}
for(const name of Object.keys(Policy.samples))$('example').add(new Option(name,name));
$('example').onchange=pick;$('mode').onchange=()=>reset();
$('run').onclick=()=>{
  try{
    const compiled=Policy.compile($('code').value);compiled(sim.sensors());
    reset();fn=compiled;running=true;log('Policy compiled · assist requested');
    txt('message','Running · Freeze AI to test the 100 ms deadline.');
  }catch(e){pilot();txt('message',e.message)}
};
$('code').oninput=()=>{txt('message','Edited · compile to apply and restart.')};
$('pause').onclick=()=>pause(!paused);
$('reset').onclick=$('apply').onclick=()=>reset();
$('pilot').onclick=()=>{pilot();log('Pilot took over');pause(false)};
$('help').onclick=()=>{$('guide').showModal();pause(true)};
$('close').onclick=()=>$('guide').close();
txt('api','Sensor names · '+Policy.fields.join(', '));
function tabs(selector,choose){
  const list=all(selector+' button');
  list.forEach((b,i)=>b.onclick=()=>{list.forEach(o=>o.classList.toggle('on',o===b));choose(i)});
}
tabs('nav',i=>['policy','inspect','setup','board'].forEach((x,j)=>$(x).hidden=i!==j));
tabs('#views',i=>view=i);
for(const [key,name] of Object.entries(buttons)){
  const b=document.createElement('button');b.textContent=name;b.dataset.fault=key;
  b.onclick=()=>{
    if(replay)pilot();
    if(faults[key])delete faults[key];else faults[key]=true;
    log(name+(faults[key]?' on':' off'));updateFaults();
  };$('faults').append(b);
}
$('clear').onclick=()=>{if(replay)pilot();faults={};updateFaults();log('Faults cleared')};
addEventListener('keydown',e=>{
  if($('guide').open||e.ctrlKey||e.metaKey||e.altKey)return;
  if(e.code==='Escape'){pilot();return}
  if(['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName))return;

  if(e.code==='Space'){e.preventDefault();if(!e.repeat)pause(!paused)}
  if(/^Key[WASDQERF]$/.test(e.code)){
    if(running||replay)pilot();keys.add(e.code[3]);
  }
});
addEventListener('keyup',e=>keys.delete(e.code[3]));
addEventListener('blur',()=>{keys.clear();pause(true)});
function liveInput(){
  const stick=(a,b)=>Number(keys.has(a))-Number(keys.has(b));
  const gamepad=$('pad').checked&&navigator.getGamepads?.()[0];
  function axis(n){const x=gamepad?gamepad.axes[n]||0:0;return Math.abs(x)>.15?x:0}
  const forward=stick('W','S')||-axis(1),right=stick('D','A')||axis(0),up=stick('R','F')||-axis(3),turn=stick('E','Q')||axis(2);
  if(running&&(forward||right||up||turn))pilot();
  const input={assist:running,faults:{...faults},wind:$('weather').value==='Wind'?1.3:0,rain:$('weather').value==='Rain'};
  if(forward||right||up||turn)Object.assign(input,{forward,right,up,turn});
  if(running&&sim.tick%5===0){
    try{input.advice=fn(sim.sensors())}
    catch(e){pilot();input.assist=false;txt('message',e.message)}
  }
  return input;
}
function tick(){
  if(record.inputs.length>=36000||replay&&sim.tick>=replay.inputs.length){
    if(replay){log('End of replay');replay=null}
    else log('Recording limit · save and reset');
    pause(true);return;
  }
  const input=replay?replay.inputs[sim.tick]:liveInput();
  if(replay){faults={...input.faults};updateFaults()}
  record.inputs.push(input);
  const s=sim.advance(input,world.at(sim.state.t,config.mode));
  if(!s.aiVideo||input.faults?.freeze){lastImage=null;lastSample=-1}
  const status=s.source+' · '+(s.accepted?'accepted':s.reason)+(s.collision?' · '+s.collision:'');
  if(status!==last){log(status);last=status}
  const raw=sim.lastInput?.raw;
  if(raw)packet=Array.from(raw,v=>v.toString(16).padStart(2,'0')).join(' ');
  const mode=!s.aiVideo&&(input.faults?.aiOff||input.faults?.brownout||input.faults?.restart)?'off':s.accepted?'active':'idle';
  const bucket=powerStats[mode]??={sum:0,n:0};bucket.sum+=s.power;bucket.n++;
  if(sim.tick%5===0){
    const a=sim.sensors();
    history.push([s.t,Math.hypot(s.vx,s.vz),a.range_mm/1000,s.voltage,s.current,s.power,s.source,s.reason,s.minPedestrian,s.contacts,s.z,s.x,s.acceleration,s.energyWh]);
  }
}
$('step').onclick=()=>{pause(true);tick()};
function save(data,name){
  const url=URL.createObjectURL(new Blob([data],{type:'application/octet-stream'}));
  const a=document.createElement('a');a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
$('csv').onclick=()=>save(['s,speed_mps,range_m,V,A,W,source,reason,min_ped_m,contacts,debug_z_m,debug_x_m,accel_mps2,Wh',...history.map(r=>r.map(x=>x===Infinity?'':x).join(','))].join('\n'),'nuron-telemetry.csv');
$('save').onclick=()=>save(JSON.stringify(record),'nuron-inputs.json');
$('load').onclick=()=>$('open').click();
$('open').onchange=async e=>{
  try{const file=e.target.files[0];if(!file)return;
    if(file.size>16000000)throw Error('Too large');
    reset(validateTape(JSON.parse(await file.text())));
  }catch(err){log('Invalid recording · '+err.message)}
  finally{e.target.value=''}
};
$('replay').onclick=()=>record.inputs.length?reset(record):log('Record a run first');
function validateTape(t){
  const invalid=()=>{throw Error('Expected whoop.inputs.1')};
  const c=t.config;
  if(t.format!=='whoop.inputs.1'||!c||!['street','quiet','rush'].includes(c.mode)||
     !Number.isInteger(c.seed)||c.seed<0||c.seed>4294967295||!['estimated','ideal'].includes(c.profile)||
     !Array.isArray(t.inputs)||!t.inputs.length||t.inputs.length>36000)invalid();
  for(const x of t.inputs){
    if(!x||typeof x.assist!=='boolean')invalid();
    for(const [k,v] of Object.entries(x)){
      if(['up','right','forward','turn','wind','adviceTimeMs'].includes(k)){
        if(!Number.isFinite(v)||Math.abs(v)>(k==='wind'?10:k==='adviceTimeMs'?360000:1))invalid();
      }else if(k==='faults'){
        if(!v||typeof v!=='object'||Object.entries(v).some(([f,b])=>!Object.hasOwn(buttons,f)||typeof b!=='boolean'))invalid();
      }else if(k==='advice'){
        if(!v||!['vx','vy','yaw','confidence'].every(f=>Number.isSafeInteger(v[f])))invalid();
      }else if(!['assist','rain'].includes(k)||typeof v!=='boolean')invalid();
    }
  }
  return t;
}
function drone(g,s){
  g.push(s.x,s.y,s.z,s.yaw,s.pitch,s.roll);
  const arm=sim.model.armXY_m,r=sim.model.propDiameter_m/2;
  // Corner forward. The 40 mm board and motor span are a simulation study.
  g.push(0,0,0,Math.PI/4,0,0);
  g.box(0,0,0,.04,.024,.04,'#242732');
  g.pop();
  for(const x of [-arm,arm])for(const z of [-arm,arm]){
    g.rod(0,0,0,x,0,z,.004,'#242732',6);
    g.cyl(x,0,z,r+.003,.009,z>0?'#ffcc55':'#272b30',14);
    g.cyl(x,.005,z,r,.001,'#858991',14);
  }
  g.pop();
}
let adaptive=1;
function fit(el){
  const setting=$('renderScale').value;
  const ratio=devicePixelRatio*(el!==canvas?1:setting==='auto'?adaptive:Number(setting));
  const w=Math.round(el.clientWidth*ratio),h=Math.round(el.clientHeight*ratio);
  if(el.width!==w||el.height!==h){el.width=w;el.height=h}
}
function draw(){
  const s=sim.state,a=sim.sensors(),speed=Math.hypot(s.vx,s.vz),weather=$('weather').value;
  fit(canvas);fit(ctx.canvas);fit(plot.canvas);
  moving.clear();world.actors(s.t,config.mode,moving);
  let camera=s;
  if(view){
    drone(moving,s);
    camera=view===2?{x:s.x,y:s.y+7,z:s.z,yaw:0,pitch:Math.PI/2,roll:0}:
      {x:s.x-0.53*Math.sin(s.yaw),y:s.y+.19,z:s.z-0.53*Math.cos(s.yaw),yaw:s.yaw,pitch:.23,roll:0};
  }
  if(render)render.draw(moving,camera);
  txt('pilotFeed',s.pilotVideo?'●  PILOT VIDEO':'×  VIDEO LOST');
  $('pilotFeed').style.color=s.pilotVideo?'var(--mint)':'#ff9b75';
  canvas.style.visibility=(!view&&!s.pilotVideo)?'hidden':'visible';
  canvas.style.filter=weather==='Dusk'?'brightness(.61) sepia(.26) hue-rotate(-28deg)':weather==='Rain'?'saturate(.4) brightness(.8)':'';
  const w=ctx.canvas.width,h=ctx.canvas.height;
  ctx.clearRect(0,0,w,h);
  if(weather==='Rain'){
    ctx.strokeStyle='#deefff77';ctx.beginPath();
    for(let n=0;n<170;n++){const x=(n*479+120*s.t)%w,y=(n*257+500*s.t)%h;ctx.moveTo(x,y);ctx.lineTo(x+3,y+14)}
    ctx.stroke();
  }
  if(!view){
    ctx.lineWidth=2;ctx.strokeStyle='#fff';ctx.beginPath();
    for(const d of [-1,1]){ctx.moveTo(w/2+6*d,h/2);ctx.lineTo(w/2+22*d,h/2)}
    ctx.arc(w/2,h/2,3,0,Math.PI*2);ctx.stroke();
  }
  txt('source',(replay?'REPLAY  /  ':'')+s.source.toUpperCase());txt('clock',clock(s.t));
  txt('hint',$('debug').checked?'WORLD   X '+s.x.toFixed(2)+'   Y '+s.y.toFixed(2)+'   Z '+s.z.toFixed(2)+' m':paused?'PAUSED  ·  Space to resume':s.accepted?'ASSIST ACTIVE   ·   Move a stick to take over':s.reason==='assist off'?'W A S D   Move     Q E   Turn     R F   Altitude':s.reason.toUpperCase());
  const values=[['SPEED',speed.toFixed(2),'m/s'],['RANGE',a.range_valid?(a.range_mm/1000).toFixed(2):'—','m'],['BATTERY',s.voltage.toFixed(2),'V'],['POWER',s.power.toFixed(1),'W'],['AGE',s.ageMs<0?'—':s.ageMs,'ms']];
  $('meters').innerHTML=values.map(([k,v,u])=>'<div><small>'+k+'</small><b>'+v+' <span>'+u+'</span></b></div>').join('');
  const fmt=v=>Number.isFinite(v)?v.toFixed(2):'—';
  txt('packet',[
    'Control       '+s.source+' / '+s.reason,'Sequence      '+(s.seq??'—')+'   Mask '+(sim.lastInput?.mask??'—'),
    'Flow mm/s     '+(a.flow_valid?a.flow_vx+' / '+a.flow_vy:'invalid'),'Odometry mm   '+a.odom_x+' / '+a.odom_z,
    'AI camera     '+(s.aiVideo?'live':'lost')+'   Pilot '+(s.pilotVideo?'live':'lost'),
    'Used          '+s.energyWh.toFixed(4)+' Wh',
    'Bystander min '+fmt(s.minPedestrian)+' m','Contacts      '+s.contacts+'   Switches '+s.controlChanges,
    'Acceleration  '+fmt(s.acceleration)+' m/s²','Last packet · hex',packet||'—'].join('\n'));
  if(!$('inspect').hidden)preview(s);
  else if(lastImage)invalidatePreview('BUFFERING');
  const pw=plot.canvas.width,ph=plot.canvas.height;
  plot.clearRect(0,0,pw,ph);plot.lineWidth=1;plot.strokeStyle='#33343a';
  for(let j=1;j<5;j++){plot.beginPath();plot.moveTo(18,ph*j/5);plot.lineTo(pw-18,ph*j/5);plot.stroke()}
  const window=history.slice(-200);
  for(const k of [1,2]){
    plot.beginPath();plot.lineWidth=2*devicePixelRatio;plot.strokeStyle=k===1?'#ffcc55':'#70e0c2';
    window.forEach((v,i)=>plot.lineTo(18+(pw-36)*(200-window.length+i)/199,ph*(.91-.194*Math.min(v[k],4))));
    plot.stroke();
  }
}
let stamp=performance.now(),fpsAt=stamp,frames=0;
function frame(now){
  if(!paused){
    elapsed+=Math.min(.18,(now-stamp)/1000)*Number($('rate').value);
    while(!paused&&elapsed>=.01){elapsed-=.01;tick()}
  }
  stamp=now;frames++;
  if(now-fpsAt>900){
    const fps=1000*frames/(now-fpsAt);
    if(document.visibilityState==='visible'&&!paused&&$('renderScale').value==='auto'){
      if(fps<20)adaptive=Math.max(.5,adaptive-.25);
      else if(fps>50)adaptive=Math.min(1,adaptive+.25);
    }
    txt('fps',Math.round(fps)+' FPS');frames=0;fpsAt=now;
  }
  draw();requestAnimationFrame(frame);
}

// Render-decimated camera preview is observational only. It cannot influence the 100 Hz loop.
const pixelBuffer=document.createElement('canvas');pixelBuffer.width=88;pixelBuffer.height=54;
const sampleCtx=pixelBuffer.getContext('2d',{willReadFrequently:true});
const outputCtx=$('pixels').getContext('2d');
// This kernel has no imports, camera I/O or connection to the control loop.
function loadVision(){
  try{
    const bytes=Uint8Array.from(atob(globalThis.NuronVision),c=>c.charCodeAt(0));
    const module=new WebAssembly.Module(bytes);
    if(WebAssembly.Module.imports(module).length)return null;
    return new WebAssembly.Instance(module).exports;
  }catch{return null}
}
const vision=loadVision();
function invalidatePreview(message){
  lastImage=null;lastSample=-1;
  outputCtx.clearRect(0,0,88,54);
  txt('vision',message);
}
$('edgeMode').onchange=()=>invalidatePreview('BUFFERING');
function preview(s){
  txt('watts','Mean synthetic load · '+Object.entries(powerStats).map(([k,v])=>k+' '+(v.sum/v.n).toFixed(2)+' W').join(' / '));
  if(!s.aiVideo||view!==0||!render||faults.freeze||!vision){
    invalidatePreview(!s.aiVideo?'NO AI VIDEO':faults.freeze?'AI FROZEN':!vision?'VISION UNAVAILABLE':'SELECT FPV');
    return;
  }
  if(s.t-lastSample<.04)return;
  if(lastImage){
    outputCtx.putImageData(lastImage.pixels,0,0);
    txt('vision','SIM · '+Math.round((s.t-lastSample)*1000)+' ms delay\n'+lastImage.cost.toFixed(2)+' ms incl. readback\nMean '+lastImage.mean+' / 255\nEdges X '+lastImage.x+' · Y '+lastImage.y);
  }else invalidatePreview('BUFFERING');
  const begin=performance.now();
  sampleCtx.drawImage(canvas,0,0,88,54);
  const pixels=sampleCtx.getImageData(0,0,88,54),d=pixels.data;
  const count=88*54,grey=new Uint8Array(vision.memory.buffer,vision.samples(),count);
  for(let i=0;i<count;i++){
    const j=i*4;
    grey[i]=(77*d[j]+150*d[j+1]+29*d[j+2])>>8;
  }
  if(!vision.inspect(count)){
    invalidatePreview('INVALID CROP');return;
  }
  const edges=new Uint8Array(vision.memory.buffer,vision.edges_out(),count);
  const edge=$('edgeMode').checked;
  for(let i=0;i<count;i++){
    const j=i*4,v=edge?Math.min(255,edges[i]*3):grey[i];
    d[j]=v;d[j+1]=edge?v*0.8:v;d[j+2]=edge?v*0.33:v;
  }
  lastSample=s.t;
  lastImage={pixels,cost:performance.now()-begin,mean:Math.round(vision.light()/count),
             x:(vision.across()/(87*54)).toFixed(1),y:(vision.down()/(88*53)).toFixed(1)};
}
const placement=/*PLACEMENT*/null;
function cad(){
  const map=$('boardmap').getContext('2d');
  const colours={DEC_SCLK:'#70e0c2',CAM_CLK_DISABLE:'#c2a1ff',CAM_PCLK:'#ffcc55',GND:'#7eb9ff','3V3_AI_MAIN':'#ff9880'};
  const pads=Object.entries(placement.pads),detailRefs=['R308','C313','U304','R309'];
  const isDetail=()=>$('zoom').getAttribute('aria-pressed')==='true';
  const scale=()=>isDetail()?27:10.4;
  const project=(x,y)=>isDetail()?[250+(x+3.5)*27,250+(y+2.5)*27]:[250+x*10.4,250+y*10.4];
  let selected='U1301',focus='';
  for(const row of placement.rows){
    const o=document.createElement('option');o.value=row[0];$('refs').append(o);
  }
  for(const [net,colour] of Object.entries(colours)){
    const b=document.createElement('button');b.textContent=net;b.style.color=colour;
    b.dataset.net=net;b.onclick=()=>{focus=focus===net?'':net;show()};
    $('nets').append(b);
  }
  function label(text,x,y,colour='#eff1f3'){
    map.fillStyle=colour;map.font='600 16px monospace';map.fillText(text,x,y);
  }
  function dot(x,y,r,colour){
    map.fillStyle=colour;map.beginPath();map.arc(x,y,r,0,Math.PI*2);map.fill();
  }
  function show(){
    const detail=isDetail(),top=$('face').value==='F';
    const hdi=$('study').value==='hdi',routing=hdi?placement.hdi:placement;
    const counts=hdi?'48 F.Cu + 5 In1.Cu segments · 4 microvias':'43 local F.Cu segments';
    txt('copperNote',placement.rows.length+' of '+placement.total+' sites placed · '+counts);
    txt('routingNote',hdi?'PF5 and PA6 traced. Stack and reference plane unverified.':'PF5 and PA6 open.');
    $('nets').hidden=!detail;$('netinfo').hidden=!detail;
    txt('zoom',detail?'Full board':'Clock detail');
    map.fillStyle='#111216';map.fillRect(0,0,500,500);map.lineWidth=1;map.strokeStyle='#777a80';map.beginPath();
    for(const v of placement.outline)map.lineTo(...project(...v));
    map.closePath();map.fillStyle='#1d292a';map.fill();map.stroke();
    for(const pt of placement.holes){
      dot(...project(...pt),1.5*scale(),'#101114');map.stroke();
    }
    if(detail){
      map.fillStyle='#ffffff15';
      for(let x=-12;x<6;x++)for(let y=-11;y<7;y++)map.fillRect(...project(x,y),2,2);
      label('1 mm grid',391,30,'#b6c8c6');
      if(hdi)label('Solid F.Cu   /   Dashed In1.Cu   /   Via rings',16,489,'#b6c8c6');
      else label('F.Cu   /   Hollow pads are open',16,489,'#b6c8c6');
    }else label('PCB   /   40 mm',178,27,'#b6c8c6');
    if(top){
      map.lineCap='round';
      for(const [net,layer,a,b,width] of routing.tracks){
        map.setLineDash(layer==='In1.Cu'?[6,8]:[]);
        map.beginPath();map.moveTo(...project(...a));map.lineTo(...project(...b));
        map.strokeStyle=focus&&focus!==net?'#475656':colours[net];
        map.lineWidth=width*scale();map.stroke();
      }
      map.setLineDash([]);
      for(const [net,c,d] of routing.vias||[]){
        const [x,y]=project(c,d),r=detail?8:3;
        dot(x,y,r+1,'#111216');
        dot(x,y,r,focus&&focus!==net?'#677375':colours[net]);
        dot(x,y,r*0.63,'#111216');
        dot(x,y,r*0.25,focus&&focus!==net?'#677375':'#fff');
      }
    }
    for(const [ref,value,side,c,d,n] of placement.rows){
      if(side!==$('face').value)continue;
      const chosen=ref===selected;
      if(chosen)txt('part',ref+' · '+value+' · '+n+' pins · PCB offset ('+c+', '+d+') mm');
      if(!detail)dot(...project(c,d),chosen?9:Math.min(5,1.25+Math.sqrt(n)),chosen?'#ffcc55':n>6?'#79e4bf':'#a0acb7');
    }
    if(detail){
      for(const [pad,[net,c,d]] of pads){
        const [x,y]=project(c,d),pin=placement.opens[pad];
        const colour=focus&&focus!==net?'#677375':colours[net];
        dot(x,y,8,'#172020');dot(x,y,6,colour);
        if(pin){
          if(!hdi)dot(x,y,3,'#172020');
          label(pin+' · '+(hdi?pad.split('.')[1]:'OPEN'),x-(pin==='PF5'?80:114),y+(pin==='PF5'?-16:5),colour);
        }
        if(pad==='U303.9')label(pad,x+16,y+5,colour);
        if(pad==='U1301.R15')label('R15',x-28,y-26,colour);
      }
      for(const [ref,dx,dy] of [['U304',-24,65],['R308',19,-5],['C313',14,5],['R309',-20,30]]){
        const row=placement.rows.find(r=>r[0]===ref);
        const [x,y]=project(row[3],row[4]);
        label(ref,x+dx,y+dy,selected===ref?'#ffcc55':'#d3e0df');
      }
      for(const b of $('nets').children)b.setAttribute('aria-pressed',b.dataset.net===focus);
      txt('netinfo',focus?focus+' · '+routing.lengths[focus].toFixed(3)+' mm planar':'Select a net to see its drawn length.');
    }
    txt('cadinfo',placement.rows.length+' PLACED · SHA256 '+routing.sha.slice(0,12));
  }
  function choose(ref,detail){
    selected=ref;focus='';$('zoom').setAttribute('aria-pressed',detail);
    const row=placement.rows.find(r=>r[0]===ref);
    if(row)$('face').value=row[2];
    else txt('part','Pick a marker.');
    show();
  }
  $('find').oninput=()=>{
    const ref=$('find').value.trim().toUpperCase();
    if(!placement.rows.some(r=>r[0]===ref)){
      choose('',false);txt('part','No matching reference on this board.');return;
    }
    choose(ref,detailRefs.includes(ref));
  };
  $('study').onchange=show;
  $('face').onchange=()=>{$('find').value='';choose('',false)};
  $('zoom').onclick=()=>{
    const detail=!isDetail();
    $('find').value='U304';choose('U304',detail);
  };
  $('boardmap').onclick=e=>{
    const b=e.currentTarget.getBoundingClientRect(),factor=Math.min(b.width,b.height)/500;
    const u=(e.clientX-b.left-b.width/2)/factor+250,v=(e.clientY-b.top-b.height/2)/factor+250;
    const distance=(x,y)=>{const [a,b]=project(x,y);return Math.hypot(a-u,b-v)};
    if(isDetail()){
      const points=pads.map(([id,[net,x,y]])=>[distance(x,y),id,net]);
      if($('study').value==='hdi'){
        for(const [net,x,y] of placement.hdi.vias)points.push([distance(x,y),'',net]);
      }
      const nearest=points.sort((a,b)=>a[0]-b[0])[0];
      if(nearest[0]<20){
        focus=nearest[2];
        if(nearest[1]){selected=nearest[1].split('.')[0];$('find').value=selected}
        show();
      }
      return;
    }
    const near=placement.rows.filter(p=>p[2]===$('face').value)
      .map(p=>[distance(p[3],p[4]),p[0]]).sort((a,b)=>a[0]-b[0])[0];
    if(near&&near[0]<16){$('find').value=near[1];$('find').oninput()}
  };
  choose(selected,false);
}
cad();pick();requestAnimationFrame(frame);
