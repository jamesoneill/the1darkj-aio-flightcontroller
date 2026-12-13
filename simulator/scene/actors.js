// SPDX-License-Identifier: MIT
// Adapted from the original the1darkj WHOOP AIO procedural street exercise.
/* Deterministic street life. All distances in metres. No state survives a reset.
 * One t drives gait and traffic, including the crossing reservation windows.
 * The caller can pass null as g for a cheap collision-only query. */
function drawActors(g, t) {
  const boxes = [], pi = Math.PI;
  const wrap = (x, n) => x - n * Math.floor(x / n);
  const sat = x => Math.max(0, Math.min(1, x));
  const ease = x => x * x * (3 - 2 * x);
  const period = 18, hold = 8, epoch = t + 2.68;
  // Constant speed segment with matched acceleration and braking ramps.
  function distance(u, time, length, ramp) {
    const v = length / (time - ramp);
    if (u <= 0) return 0;
    if (u >= time) return length;
    if (u < ramp) return .5 * v * u*u/ramp;
    if (u > time - ramp) return length - .5 * v * (time-u)**2/ramp;
    return (u - .5 * ramp) * v;
  }

  const coats = ['#e85235','#187eab','#c47835','#824884','#1c7272','#4559a0','#cd365b','#daa72f','#386b5a','#884438','#283d53','#739595'];
  const hair = ['#472f2c','#20202c','#543125','#c7b1a3','#cb813d','#221f22'];
  const skin = ['#db9870','#965237','#f0b38a','#834929','#c78654','#e6b089'];
  const pants = ['#2a3448','#364b5a','#42475c','#292c38','#596773','#534046'];
  function walker(x, y, z, yaw, id, travelled, walking) {
    const size = [.99,1.04,.935,1.0,.96,1.02][id%6];
    const side = Math.abs(Math.sin(yaw)), width = (.61 + side * .42)*size;
    const depth = (1.03 - side * .42)*size;
    const height = 1.88*size;
    boxes.push({x,y:y+height/2,z,w:width,h:height,d:depth,type:'pedestrian'});
    if (!g) return;
    const jacket = coats[id%12], trouser = pants[(id*5)%6], shoe = id%3 ? '#212630' : '#f7edd9';
    const face = skin[(id*5)%6], top = hair[id%6], cap = id%4===1, bag = id%3===0;
    const stride = 1.28 * size, phase = wrap(travelled/stride + id*.233, 1);
    const hip = (.88 - .018 * Math.cos(4*pi*phase)*walking) * size;
    const swing = Math.cos(phase*2*pi)*walking;
    g.push(x,y,z,yaw);
    for (let sign = -1; sign <= 1; sign+=2) {
      // Plant each foot for half the stride. Solve the two equal leg links
      // in the sagittal plane, so the knee bends towards the front.
      const p = wrap(phase + (sign<0 ? .5 : 0),1)*2, u = p-1;
      const fz = stride * (p<1 ? .25-.5*p : -.25+.5*ease(u)) * walking;
      const fy = (.104 + (p<1 ? 0 : .133*Math.sin(pi*u)*walking))*size;
      const dy = hip-fy, reach = Math.hypot(dy,fz);
      const bend = Math.sqrt(Math.max(0,(.424*size)**2 - .25*reach*reach))/reach;
      const ky = .5*(hip+fy) + bend*fz, kz = .5*fz + bend*dy, lx=sign*.097*size;
      g.rod(lx,hip,0,lx,ky,kz,.083*size,trouser,6);
      g.rod(lx,ky+.017*size,kz,lx,fy,fz,.068*size,trouser,6);
      g.box(lx,fy-.041*size,fz+.043*size,.139*size,.122*size,.233*size,shoe);
      const ax = .211*size*sign, hand = -sign*swing;
      const ey = hip+.195*size, ez = .145*size*hand;
      const hy = hip+(-.064+.061*hand*hand)*size, hz = (.285*hand+.076)*size;
      g.rod(ax*.88,hip+.45*size,.017*size,ax,ey,ez,.074*size,jacket,6);
      g.rod(ax,ey+.012*size,ez,ax,hy,hz,.061*size,jacket,6);
      g.box(ax,hy-.015*size,hz,.105*size,.136*size,.114*size,face);
    }
    g.push(0,hip,0,.085*swing,.043*walking);
    g.box(0,.201*size,0,.358*size,.557*size,.257*size,jacket);
    g.box(0,.481*size,0,.31*size,.066*size,.25*size,id%3===0?'#ffcc62':jacket);
    g.box(0,.534*size,0,.137*size,.092*size,.144*size,face);
    g.box(0,.689*size,.018*size,.236*size,.278*size,.229*size,face);
    g.box(0,.703*size,-.076*size,.245*size,.241*size,.092*size,top);
    g.box(0,.818*size,0,.265*size,.104*size,.268*size,cap?jacket:top);
    if (cap) g.box(0,.78*size,.159*size,.245*size,.026*size,.141*size,jacket);
    if (id%4===2) g.box(0,.64*size,-.158*size,.106*size,.242*size,.106*size,top);
    if (bag) {
      g.box(0,.202*size,-.182*size,.296*size,.412*size,.152*size,'#273549');
      g.box(0,.144*size,-.262*size,.249*size,.145*size,.04*size,'#48586a');
      for (const i of [-1,1]) g.box(.126*i*size,.335*size,.13*size,.042*size,.294*size,.024*size,'#273549');
    }
    g.pop(); g.pop();
  }
  // The outer paths run well past the playable area before recycling.
  for (let lane=0;lane<4;lane++) {
    const sign = lane<2 ? -1 : 1, dir = lane%2===0 ? sign : -sign;
    for (let k=0;k<7;k++) {
      const id=4+lane*7+k, travel=t*(1.12+.077*lane);
      const z = wrap(16 + [3,14,6,21][lane] + k*24 + dir*travel,168)-16;
      const worldZ = z>114 ? z-168 : z;
      if (worldZ < -48 || worldZ>108) continue;
      walker(sign*(lane%2===0?5.80:6.65),.15,worldZ,dir>0?0:pi,id,travel,1);
    }
  }
  for (let i=0;i<4;i++) {
    const far = i>=2, reverse = (i%2)!==0;
    const fromLeft = ((Math.floor(epoch/period) + i)%2===0);
    const u = wrap(epoch,period)-(reverse ? 1.0 : 0);
    const time = hold-(reverse ? 1.0 : 0);
    const path = distance(u,time,9.82,.72);
    const x = (path-4.91)*(fromLeft?1:-1);
    const floor = .15 * ease(sat((Math.abs(x)-4.1)/.48));
    const pace = ease(sat(Math.min(u,time-u)/.72));
    // At the end of a crossing, turn on the pavement while traffic passes.
    const turn = ease(sat((u-time-1.5)/1.45));
    const yaw = (fromLeft?1:-1) * (.5*pi - pi*turn);
    walker(x,floor,(far?55:9)+(reverse?.63:-.63),yaw,i,path,pace);
  }

  const paints=['#307493','#c1403b','#efede3','#193d60','#e2aa36','#4a8074','#adc0c5','#865872','#dadce2','#304452'];
  function vehicle(x,z,dir,id,van,stopped,parked) {
    const colour = van ? (id%2?'#efebe0':'#399497') : paints[id%paints.length];
    const glass='#2c4454', dark='#1c2934', rim='#c7d0cf';
    const length = van?4.38:3.82, half=length/2, w=van?1.51:1.43;
    const high=van?2.13:1.47;
    boxes.push({x,y:high/2,z,w:w+.12,h:high,d:length+.04,type:van?'van':'car'});
    if (!g) return;
    g.push(x,0,z,dir>0?0:pi);
    const wheelbase = half-.615;
    // Lower panels, bumpers and cills.
    g.box(0,.586,0,w,.64,length,colour);
    g.box(0,.37,0,w+.008,.126,length+.013,dark);
    g.box(0,.904,0,w-.049,.07,length-.063,colour);
    if (van) {
      g.box(0,1.479,-.65,w-.03,1.20,length-1.35,colour);
      g.box(0,1.433,.455,w-.11,.999,1.17,glass);
      g.box(0,2.011,-.49,w-.052,.159,length-1.28,colour);
      g.box(0,1.47,-half+.013,.019,1.125,.046,'#4b5151');
      g.box(.121,1.051,-half+.014,.156,.036,.051,dark);
    } else {
      g.box(0,1.15,-.21,w-.14,.493,2.036,glass);
      g.box(0,1.401,-.24,w-.098,.118,2.089,colour);
      g.box(0,1.135,-1.44,w-.16,.517,.788,glass);
      g.box(0,1.392,-1.421,w-.099,.119,.86,colour);
    }
    // Front windscreen, body-coloured pillars and cabin edges.
    const windStart=van?1.021:.767, run=van?.355:.476, rise=van?.923:.466;
    const angle = -Math.atan2(run,rise), span=Math.hypot(rise,run);
    g.push(0,.917+rise*.5,windStart+run*.5,0,angle);
    g.box(0,0,-.203,w-.165,span,.415,'#466473');
    for (const side of [-1,1]) g.box(side*(w/2-.065),0,0,.074,span+.074,.079,colour);
    g.pop();
    for (let s=-1;s<=1;s+=2) {
      const edge=s*w*.5;
      g.box(edge*.943,van?1.423:1.149,van?.195:-.329,.07,van?1.041:.48,.102,colour);
      g.box(edge*.938,van?1.431:1.146,van?-.05:-1.742,.085,van?1.024:.474,.143,colour);
      g.box(edge,.813,van?.379:-.143,.032,.035,.183,dark);
      g.box(edge,1.044,windStart,.116,.101,.183,colour);
      if (van) g.box(edge*.993,1.361,-1.008,.055,.206,1.865,'#e9af43');
      for (const front of [-1,1]) {
        const wz=front*wheelbase;
        g.rod(edge*.74,.29,wz,edge+s*.042,.29,wz,.29,'#1a222b',10);
        g.rod(edge+s*.033,.29,wz,edge+s*.053,.29,wz,.161,rim,8);
      }
      g.box(edge*.758,.727,half,.296,.155,.041,parked?'#a9c1c7':'#ffefbe');
      g.box(edge*.806,.718,-half,.237,.203,.036,stopped&&!parked?'#ff3628':'#981f28');
    }
    g.box(0,.64,half,.668,.211,.034,dark);
    g.box(0,.553,half+.012,.468,.114,.026,'#f0f0e7');
    g.box(0,.585,-half-.012,.468,.114,.026,'#ffd541');
    g.pop();
  }
  // Two timetable slots use a minibus and a cyclist. The lane reservation
  // and the staggered approach to each zebra are shared with other traffic.
  function transit(x,z,dir,bike,braked){
    const w=bike?.8:1.98,h=bike?1.94:2.88,d=bike?1.98:7.34;
    boxes.push({x,y:h/2,z,w,h,d,type:bike?'cyclist':'bus'});
    if(!g)return;
    g.push(x,0,z,dir>0?0:pi);
    const steel='#263543',red='#c4372c',glass='#384c61',light='#ffdd79';
    if(bike){
      for(const q of [-1,1]){
        const a=.56*q;
        for(let j=0;j<12;j++){
          const rim=k=>[0,.36+.34*Math.cos(k*pi/6),a+.34*Math.sin(k*pi/6)];
          g.rod(...rim(j),...rim(j+1),.031,steel,5);
          if(j%3===0)g.rod(0,.36,a,...rim(j),.009,steel,4);
        }
        g.rod(0,.36,a,0,.32,0,.03,red,5);g.rod(0,.36,a,0,.91,a*.65,.03,red,5);
        const phase=braked?0:t*7;
        const foot=.37+q*.14*Math.cos(phase);
        g.rod(q*.1,.94,-.14,q*.12,.66,.17,.075,steel,6);
        g.rod(q*.12,.66,.17,q*.12,foot,q*.13*Math.sin(phase),.064,steel,6);
        g.rod(q*.16,1.38,.06,q*.28,1.05,.38,.053,'#ffbd29',6);
      }
      g.rod(0,.9,-.35,0,.9,.35,.034,red,6);
      g.rod(0,.94,-.14,0,1.39,.06,.21,'#ffbd29',7);
      g.ball(0,1.63,.14,.136,.17,.14,'#b37953',8);
      g.ball(0,1.74,.14,.162,.112,.183,'#f9faf7',8);
      g.rod(-.32,1.05,.38,.32,1.05,.38,.035,steel,6);
    }else{
      g.box(0,1.58,0,1.89,2.43,7.2,red);
      g.box(0,1.78,0,1.92,1.06,7.23,glass);
      g.box(0,.96,0,1.93,.21,7.23,'#f7dba2');
      for(const q of [-1,1]){
        for(let j=-3;j<=3;j++)g.box(.96*q,1.77,j,.02,1.1,.06,red);
        for(const a of [-2.18,2.18])g.rod(.77*q,.43,a,.98*q,.43,a,.423,steel,10);
        g.box(.69*q,.77,3.64,.3,.18,.034,light);
        g.box(.68*q,.74,-3.64,.24,.18,.034,braked?'#ff5b46':'#831527');
      }
      g.sign(0,2.53,-3.62,1.21,.34,'12',steel,light);
    }
    g.pop();
  }
  const bays = [-24,-12,18,25,36,45,66,78];
  for (let j=0;j<bays.length;j++) {
    vehicle(-3.48,bays[j],1,j*3,false,true,true);
    vehicle(3.48,bays[j],-1,j*7+1,false,true,true);
  }
  // Each vehicle brakes for both crossings. The shared timetable holds the
  // whole lane clear before any pedestrian steps down from the pavement.
  const ramp=2.35, cruise=46/(period-hold-ramp);
  for (const dir of [-1,1]) for (let j=0;j<4;j++) {
    const u=wrap(epoch-j*period+period,4*period)-period;
    let along;
    if (u<0) along=u<-ramp?cruise*(u+ramp/2):-.5*cruise*u*u/ramp;
    else if (u<=period+hold) along=distance(u-hold,period-hold,46,ramp);
    else {
      const dt=u-period-hold;
      along=46+(dt<ramp?.5*cruise*dt*dt/ramp:cruise*(dt-ramp/2));
    }
    const z=(dir>0?2.16:61.84)+dir*along;
    if(z < -49 || z > 109) continue;
    const braked=(u>=-ramp&&u<=hold)||(u>=period-ramp&&u<=period+hold);
    if(j===0&&dir<0)transit(1.64,z,dir,false,braked);
    else if(j===1&&dir>0)transit(-1.8,z,dir,true,braked);
    else vehicle(-dir*1.8,z,dir,j*3+(dir>0?3:1),j===(dir>0?2:1),braked,false);
  }
  return boxes;
}
