/*
 * Issue 5 • discrete training plant and receive adapter. No flight or hardware I/O.
 * Inputs are synthetic, SI unless labelled. See README.md for limits.
 * Keep Node and the offline browser on the same code path.
 */
(function (root) {
  'use strict';
  const clamp = (x, low, high) => Math.max(low, Math.min(x, high));
  const {sin, cos, atan2, hypot, sqrt, round, abs} = Math;
  const STEP_US = 10000, DT = STEP_US / 1e6, G = 9.80665;
  // Checked against firmware/ai_link.h by test.cjs. The native receiver is authoritative.
  const WIRE = Object.freeze({
    VERSION:1, MAGIC_0:166, MAGIC_1:195, MAX_PAYLOAD:40, MAX_AGE_US:100000,
    ADVISORY_TYPE:2, LIMIT_MMPS:500, LIMIT_YAW_MRADPS:500
  });
  function crc16(bytes, count = bytes.length) {
    let r = 65535;
    for (let i=0; i<count; ++i) {
      r ^= bytes[i] << 8;
      for (let j=0; j<8; ++j) r = ((r << 1) ^ (r & 32768 ? 0x1021 : 0)) & 65535;
    }
    return r;
  }
  const intIn = (x,a,b) => Number.isInteger(x) && x>=a && x<=b;
  // A malformed object becomes a rejected packet, never an integer-coerced suggestion.
  function encode(advice, seq, us) {
    if (!advice || ![advice.vx,advice.vy,advice.yaw].every(x => intIn(x,-32768,32767))
        || !intIn(advice.confidence,0,255) || !intIn(seq,0,65535) || !intIn(us,0,4294967295))
      return new Uint8Array(0);
    const raw = new Uint8Array(20), b = new DataView(raw.buffer);
    raw.set([WIRE.MAGIC_0,WIRE.MAGIC_1,WIRE.VERSION,WIRE.ADVISORY_TYPE]);
    b.setUint16(4,seq,true); b.setUint32(6,us,true);
    raw[10] = 7;
    b.setInt16(11,advice.vx,true); b.setInt16(13,advice.vy,true);
    b.setInt16(15,advice.yaw,true); raw[17]=advice.confidence;
    b.setUint16(18,crc16(raw,18),true);
    return raw;
  }
  // Bits map to the fields of ai_link_safety_t in declaration order.
  const SAFE = 63;
  const safetyNames=['radio lost','pilot override','disarmed','range invalid','flow invalid','battery low','FC failsafe'];
  function unsafeReason(mask) {
    for (let i=0; i<6; ++i) if (!(mask & (1<<i))) return safetyNames[i];
    return 'FC failsafe';
  }
  class Receiver {
    constructor() {
      this.sequence = null; this.active = false; this.frame = null;
      this.reason = 'waiting';
    }
    revoke(why) { this.active=false; this.reason=why; return null; }
    // raw === null is a poll. An empty datagram is a corrupt packet.
    check(us, mask, raw=null) {
      const received = raw!==null;
      if (!intIn(us,0,4294967295) || !intIn(mask,0,127)) return this.revoke('invalid state');
      let p = this.frame;
      if (received) {
        if (!(raw instanceof Uint8Array) || raw.length!==20 ||
            raw[0]!==WIRE.MAGIC_0 || raw[1]!==WIRE.MAGIC_1 || raw[2]!==WIRE.VERSION ||
            raw[3]!==WIRE.ADVISORY_TYPE || raw[10]!==7) return this.revoke('invalid packet');
        const b=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
        if (crc16(raw,18)!==b.getUint16(18,true)) return this.revoke('checksum');
        p = {us:b.getUint32(6,true), at:us, seq:b.getUint16(4,true), vx:b.getInt16(11,true),
             vy:b.getInt16(13,true), yaw:b.getInt16(15,true), confidence:raw[17]};
      }
      if (mask!==SAFE) return this.revoke(unsafeReason(mask));
      if (!received && !this.active) return null;
      const age = (us-p.us)>>>0;
      if (age>WIRE.MAX_AGE_US || ((us-p.at)>>>0)>WIRE.MAX_AGE_US) return this.revoke('expired');
      if (abs(p.vx)>WIRE.LIMIT_MMPS || abs(p.vy)>WIRE.LIMIT_MMPS ||
          abs(p.yaw)>WIRE.LIMIT_YAW_MRADPS) return this.revoke('out of bounds');
      if (p.confidence<60 || p.confidence>100) return this.revoke('confidence');
      if (received) {
        const d = (p.seq-this.sequence)&65535;
        if (this.sequence!==null && (d===0 || d>32767)) return this.revoke('replay');
        this.frame=p; this.sequence=p.seq; this.active=true;
      }
      this.reason=received?'accepted':'cached';
      return {vx:p.vx,vy:p.vy,yaw:p.yaw,confidence:p.confidence};
    }
  }

  // Synthetic exercises only. These constants have no component or bench qualification.
  const EST = Object.freeze({
    motors:'4 × 1102', propDiameter_m:0.0381, pack:'1S2P', parallel:2,
    mass_kg:0.070, armXY_m:0.1/Math.sqrt(8), Ixx:0.000072, Iyy:0.000105, Izz:0.000072,
    motorLag_s:0.026, thrustAtReference_N:0.38, ref_V:3.7, reaction_m:0.006,
    linearDrag:0.012, quadraticDrag:0.003, density:1.225, efficiency:0.46,
    baseLoad_W:1.1, aiLoad_W:0.85, cellCapacity_Ah:0.35, cell_R:0.12,
    empty_V:3.1, full_V:4.12, softLimit_V:2.9, hullRadius_m:0.073
  });
  // Right-handed basis. Body +Y is thrust. Rotor order follows the virtual model only.
  const sx=[-1,1,1,-1], sz=[1,1,-1,-1], spin=[1,-1,1,-1];
  const stick = v => Number.isFinite(v) ? clamp(v,-1,1) : 0;
  const wrap = a => atan2(sin(a),cos(a));
  const floorAt = x => abs(x)>=4.3 ? 0.15 : 0;
  function distance(s,b) {
    return hypot(Math.max(0,abs(s.x-b.x)-b.w/2), Math.max(0,abs(s.y-b.y)-b.h/2),
                 Math.max(0,abs(s.z-b.z)-b.d/2));
  }
  function rayHeight(s,boxes) {
    let floor=floorAt(s.x);
    for (const b of boxes) {
      const top=b.y+b.h/2;
      if (top>floor && top<s.y && abs(s.x-b.x)<b.w/2 && abs(s.z-b.z)<b.d/2) floor=top;
    }
    return s.y-floor;
  }

  class Sim {
    constructor(options={}) {
      this.dt=DT;
      this.profile=options.profile || 'estimated';
      if (!['ideal','estimated'].includes(this.profile)) throw Error('Choose estimated or ideal. No measured profile is available.');
      this.model=EST; this.reset(options.seed??1);
    }
    reset(seed=this.seed) {
      this.seed=seed>>>0; this.randomState=this.seed;
      this.rx=receiver(); this.engine=this.rx instanceof NativeReceiver?'wasm':'javascript';
      this.seq=0; this.prev=null; this.lastInput=null;
      this.tick=0; this.odX=0; this.odZ=0;
      const m=this.model;
      const idle=sqrt(m.mass_kg*G/(4*m.thrustAtReference_N));
      this.state={
        t:0,x:0,y:1.85,z:0, vx:0,vy:0,vz:0, pitch:0,yaw:0,roll:0,
        p:0,q:0,r:0, ax:0,ay:0,az:0, voltage:m.full_V,current:0,power:0,soc:1,energyWh:0,
        motors:[idle,idle,idle,idle], accepted:false,reason:'waiting',source:'pilot',
        pilotVideo:true,aiVideo:true,contacts:0,closest:Infinity,collision:'',ageMs:-1,
        nearestPedestrian:Infinity,minPedestrian:Infinity,seq:null,received:false,
        distance:0, acceleration:0, controlChanges:0, suggestion:null
      };
      this.sample={}; this.measure({},[],false);
      return this.state;
    }
    noise() {
      if(this.profile==='ideal')return 0;
      this.randomState=(Math.imul(this.randomState,1664525)+1013904223)>>>0;
      return this.randomState/2147483648-1;
    }
    sensors() { return {...this.sample}; }
    measure(input,boxes,assist) {
      const f=input.faults||{},s=this.state,a=this.sample, step=this.tick, t=step*10;
      const ca=cos(s.yaw),sa=sin(s.yaw), rain=input.rain?1.8:1;
      a.time_ms=t; a.assist=assist; a.rc=!f.radio; a.camera_valid=s.aiVideo;
      a.camera_ms=Math.max(0,Math.floor(t/40)*40-40);
      a.pilot_video=s.pilotVideo; a.battery_mv=round(1000*s.voltage);
      a.yaw_mrad=round(1000*s.yaw+2*this.noise());
      a.pitch_mrad=round(1000*s.pitch+2*this.noise()); a.roll_mrad=round(1000*s.roll+2*this.noise());
      a.gyro_x=round(1000*s.p+5*this.noise()); a.gyro_y=round(1000*s.q+5*this.noise());
      a.gyro_z=round(1000*s.r+5*this.noise());
      const bx=ca*s.ax-sa*s.az, bz=sa*s.ax+ca*s.az, by=s.ay+G;
      const rY=cos(s.pitch)*by+sin(s.pitch)*bz;
      a.accel_x=round(1000*(cos(s.roll)*bx+sin(s.roll)*rY)+30*this.noise());
      a.accel_y=round(1000*(cos(s.roll)*rY-sin(s.roll)*bx)+30*this.noise());
      a.accel_z=round(1000*(cos(s.pitch)*bz-sin(s.pitch)*by)+30*this.noise());
      if(step%4===0) {
        a.range_ms=t;
        const h=rayHeight(s,boxes), tilt=cos(s.pitch)*cos(s.roll);
        a.range_valid=!f.range && tilt>0.6 && h>=.04 && h/tilt<4;
        a.range_mm=a.range_valid?round(h*1000+7*rain*this.noise()):0;
      }
      if(f.range){a.range_valid=false;a.range_mm=0;}
      if(step%2===0) {
        a.flow_ms=t;
        a.flow_valid=!!a.range_valid && !f.texture && !f.glare && hypot(s.vx,s.vz)<5;
        a.flow_vx=a.flow_valid?round(1000*(sa*s.vx+ca*s.vz)+8*rain*this.noise()):0;
        a.flow_vy=a.flow_valid?round(1000*(ca*s.vx-sa*s.vz)+8*rain*this.noise()):0;
        // Dead reckoning uses only quantised range-corrected flow and the sampled heading.
        const heading=a.yaw_mrad/1000;
        this.odX+=.02*(sin(heading)*a.flow_vx+cos(heading)*a.flow_vy);
        this.odZ+=.02*(cos(heading)*a.flow_vx-sin(heading)*a.flow_vy);
        a.odom_x=round(this.odX); a.odom_z=round(this.odZ);
      }
      if(f.texture||f.glare||!a.range_valid){a.flow_valid=false;a.flow_vx=0;a.flow_vy=0;}
      if(step%20===0){
        a.gnss_ms=t; a.gnss_valid=!f.gnss;
        a.gnss_x=round(1000*s.x+900*this.noise());a.gnss_z=round(1000*s.z+900*this.noise());
      }
      if(f.gnss || !a.gnss_valid){a.gnss_valid=false;a.gnss_x=0;a.gnss_z=0;}
    }
    advance(input={}, boxes=[]) {
      const invalid=!input || typeof input!=='object' || Array.isArray(input) ||
        ['armed','assist'].some(k=>k in input && typeof input[k]!=='boolean') ||
        ['forward','right','up','turn'].some(k=>k in input &&
          (!Number.isFinite(input[k])||Math.abs(input[k])>1)) ||
        ('faults' in input && (!input.faults||typeof input.faults!=='object'||
          Array.isArray(input.faults)||Object.values(input.faults).some(v=>typeof v!=='boolean')));
      // Treat malformed pilot samples as loss of a usable command path, even during silence.
      if(invalid)input={armed:false,assist:false,faults:{failsafe:true}};
      const s=this.state,f=input.faults||{};
      const us=(this.tick*STEP_US)>>>0;
      const [forward,right,up,turn]=[input.forward,input.right,input.up,input.turn].map(stick);
      const manual=!!(forward||right||up||turn), armed=input.armed!==false;
      const aiOff=f.brownout||f.aiOff||f.restart;
      s.pilotVideo=!f.camera;
      s.aiVideo=s.pilotVideo&&!aiOff&&!f.video&&!f.glare;
      const battery=s.voltage>=this.model.softLimit_V && s.soc>0 && !f.battery;
      const failsafe=!!(f.radio||f.failsafe||!battery);
      const assist=input.assist===true&&!manual;
      const mask=+(!f.radio) | ((assist&&s.aiVideo)<<1) | (armed<<2)
        | ((this.sample.range_valid&&!f.range)<<3)
        | ((this.sample.flow_valid&&!f.texture&&!f.glare)<<4)
        | (battery<<5) | (failsafe<<6);
      let raw=null;
      if (!aiOff && !f.freeze) {
        if (f.replay) raw=this.prev || new Uint8Array();
        else if (input.raw!==undefined) raw=input.raw instanceof Uint8Array?input.raw:new Uint8Array();
        else if (input.advice!=null) {
          const stamp=input.adviceTimeMs??(this.tick*10);
          raw=intIn(stamp,Math.max(0,this.tick*10-100),this.tick*10)?
            encode(input.advice,this.seq,(stamp*1000)>>>0):new Uint8Array();
          this.seq=(this.seq+1)&65535;
        }
        if (f.corrupt) {
          raw=raw?Uint8Array.from(raw):new Uint8Array();
          if (raw.length) raw[raw.length-1]^=1;
        }
      }
      this.lastInput={us,mask,raw};
      const a=this.rx.check(us,mask,raw);
      if(raw!==null&&a)this.prev=Uint8Array.from(raw);
      const mode=failsafe||!armed?'failsafe':a?'assist':'pilot';
      s.controlChanges+=+(s.source!==mode);
      s.source=mode; s.accepted=!!a; s.received=raw!==null; s.suggestion=a;
      s.seq=this.rx.sequence; s.ageMs=this.rx.frame?((us-this.rx.frame.us)>>>0)/1000:-1;
      s.reason=invalid?'invalid pilot sample':f.radio?'radio lost':!armed?'disarmed':!battery?'battery low':f.failsafe?'FC failsafe':
        manual?'pilot override':!input.assist?'assist off':aiOff?'AI power off':
        !s.aiVideo?'AI video lost':this.rx.reason;
      const target=mode==='failsafe'?[0,0,-0.6,0]:
        a?[a.vx/1000,a.vy/1000,0,a.yaw/1000]:[3*forward,3*right,1.6*up,2*turn];
      this.integrate(target,stick(input.wind/10)*10,!aiOff,armed&&s.soc>0);
      this.collide(boxes);
      s.t=++this.tick*DT;
      this.measure(input,boxes,!!(mask&2));
      return s;
    }
    // P velocity and PD attitude training controller. The C helper validates an
    // advisory only. Nothing here is the Betaflight controller or a motor API.
    integrate([forward,right,up,turn],wind,ai,powered) {
      const s=this.state,m=this.model;
      const ca=cos(s.yaw),sa=sin(s.yaw);
      const fwd=sa*s.vx+ca*s.vz, lateral=ca*s.vx-sa*s.vz;
      const pitch=clamp(atan2(4*(forward-fwd),G),-.55,.55);
      const roll=clamp(-atan2(4*(right-lateral),G),-.55,.55);
      const total=m.mass_kg*clamp(G+5*(up-s.vy),0,2*G)/Math.max(.7,cos(s.pitch)*cos(s.roll));
      const tx=m.Ixx*(170*(pitch-s.pitch)-20*s.p);
      const ty=m.Iyy*14*(turn-s.q);
      const tz=m.Izz*(170*(roll-s.roll)-20*s.r);
      let lift=0, mx=0,my=0,mz=0,power=m.baseLoad_W+(ai?m.aiLoad_W:0);
      const disk=Math.PI*(m.propDiameter_m/2)**2;
      for (let i=0;i<4;++i) {
        const desired=(total+(-sz[i]*tx+sx[i]*tz)/m.armXY_m+spin[i]*ty/m.reaction_m)/4;
        const rotor=powered?Math.min(s.voltage/m.ref_V,sqrt(Math.max(0,desired)/m.thrustAtReference_N)):0;
        s.motors[i]+=(rotor-s.motors[i])*(1-Math.exp(-DT/m.motorLag_s));
        const thrust=m.thrustAtReference_N*s.motors[i]**2;
        lift+=thrust;
        mx-=sz[i]*m.armXY_m*thrust; mz+=sx[i]*m.armXY_m*thrust;
        my+=spin[i]*m.reaction_m*thrust;
        power+=thrust*sqrt(thrust/(2*m.density*disk))/m.efficiency;
      }
      // Euler rigid-body equations for body rates p,q,r about body X,Y,Z.
      const {p,q,r}=s;
      s.p+=DT*(mx+(m.Iyy-m.Izz)*q*r)/m.Ixx;
      s.q+=DT*(my+(m.Izz-m.Ixx)*r*p)/m.Iyy;
      s.r+=DT*(mz+(m.Ixx-m.Iyy)*p*q)/m.Izz;
      const yawRate=(sin(s.roll)*s.p+cos(s.roll)*s.q)/Math.max(.2,cos(s.pitch));
      s.pitch=clamp(s.pitch+DT*(cos(s.roll)*s.p-sin(s.roll)*s.q),-1.3,1.3);
      s.yaw=wrap(s.yaw+DT*yawRate);
      s.roll=clamp(s.roll+DT*(s.r+sin(s.pitch)*yawRate),-1.3,1.3);
      const cy=cos(s.yaw),sy=sin(s.yaw),cr=cos(s.roll),sr=sin(s.roll),sp=sin(s.pitch);
      const drag=v=>v*(m.linearDrag+m.quadraticDrag*abs(v));
      s.ax=(lift*(-cy*sr+sy*sp*cr)-drag(s.vx-wind))/m.mass_kg;
      s.ay=(lift*cos(s.pitch)*cr-drag(s.vy))/m.mass_kg-G;
      s.az=(lift*(sy*sr+cy*sp*cr)-drag(s.vz))/m.mass_kg;
      s.acceleration=hypot(s.ax,s.ay,s.az);
      s.vx+=DT*s.ax; s.vy+=DT*s.ay; s.vz+=DT*s.az;
      s.x+=DT*s.vx; s.y+=DT*s.vy; s.z+=DT*s.vz;
      s.distance+=DT*hypot(s.vx,s.vy,s.vz);
      // Upper-voltage solution of V = Voc - R * P/V. Saturation is a model limit.
      const voc=m.empty_V+(m.full_V-m.empty_V)*s.soc;
      const R=this.profile==='ideal'?0:m.cell_R/m.parallel;
      s.power=s.soc>0?power:0;
      s.voltage=s.soc>0?(voc+sqrt(Math.max(0,voc*voc-4*R*power)))/2:0;
      s.current=s.voltage>0?s.power/s.voltage:0;
      s.energyWh+=s.power*DT/3600;
      s.soc=Math.max(0,s.soc-s.current*DT/(3600*m.parallel*m.cellCapacity_Ah));
    }
    collide(boxes) {
      const s=this.state, radius=this.model.hullRadius_m;
      const before=s.collision;
      s.collision=''; s.nearestPedestrian=Infinity;
      for (const b of boxes) {
        const gap=distance(s,b)-radius;
        s.closest=Math.min(s.closest,Math.max(0,gap));
        if (b.type==='pedestrian') {
          s.nearestPedestrian=Math.min(s.nearestPedestrian,Math.max(0,gap));
          s.minPedestrian=Math.min(s.minPedestrian,s.nearestPedestrian);
        }
        if (gap>=0) continue;
        const axes=['x','y','z'], widths=[b.w,b.h,b.d];
        const offset=axes.map(k=>s[k]-b[k]);
        let normal=offset.map((v,i)=>v-clamp(v,-widths[i]/2,widths[i]/2));
        const len=hypot(...normal);
        let depth=-gap;
        if (len>1e-9) normal=normal.map(v=>v/len);
        else {
          const d=offset.map((v,i)=>widths[i]/2-abs(v));
          const k=d.indexOf(Math.min(...d));
          normal=[0,0,0]; normal[k]=Math.sign(offset[k])||1; depth+=d[k];
        }
        const inward=Math.min(0,normal[0]*s.vx+normal[1]*s.vy+normal[2]*s.vz);
        axes.forEach((k,i)=>{s[k]+=normal[i]*depth;s['v'+k]-=inward*normal[i];});
        s.collision=b.type||'object';
      }
      const ground=floorAt(s.x)+radius;
      if(s.y<ground){s.y=ground;s.vy=Math.max(0,s.vy);s.collision=s.collision||'ground';}
      if(s.collision && before!==s.collision)s.contacts++;
    }
  }

  // Read-only comparison against the JS diagnostic path on every tick. A disagreement
  // latches the session off. The WASM return, never the diagnostic, drives the plant.
  let moduleCache;
  class NativeReceiver extends Receiver {
    constructor() {
      super();
      if(!moduleCache) moduleCache=new WebAssembly.Module(
        Uint8Array.from(atob(root.WhoopReceiverBase64),c=>c.charCodeAt(0)));
      this.c=new WebAssembly.Instance(moduleCache,{}).exports;
    }
    check(us,mask,raw=null) {
      if(this.failed)return this.revoke('receiver mismatch');
      const mirror=super.check(us,mask,raw), c=this.c;
      const n=raw===null?-1:raw instanceof Uint8Array&&raw.length<=WIRE.MAX_PAYLOAD+13?raw.length:0;
      if(n>0)new Uint8Array(c.memory.buffer,c.buffer(),n).set(raw);
      const ok=c.step(us,mask,n);
      const a=ok?{vx:c.forward(),vy:c.right(),yaw:c.yaw(),confidence:c.confidence()}:null;
      if(!intIn(us,0,4294967295)||!intIn(mask,0,127)||!!a!==!!mirror ||
        c.sequence()!==(this.sequence??-1) || (a&&Object.keys(a).some(k=>a[k]!==mirror[k]))) {
        this.failed=true;return this.revoke('receiver mismatch');
      }
      return a;
    }
  }
  function receiver(){
    if (root.WhoopReceiverBase64 && typeof WebAssembly==='object') {
      try {return new NativeReceiver();}
      catch (err) {
        if (!(err instanceof WebAssembly.CompileError)) throw err;
      }
    }
    return new Receiver();
  }
  const api={Sim,Receiver,NativeReceiver,encode,crc16,WIRE,STEP_US,EST};
  root.WhoopCore=api;
  if(typeof module==='object'&&module.exports)module.exports=api;
})(globalThis);
