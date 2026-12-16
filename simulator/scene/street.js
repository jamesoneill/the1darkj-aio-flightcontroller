// SPDX-License-Identifier: MIT
// Adapted from the original the1darkj WHOOP AIO procedural street exercise.
// Fictional high street. +Z runs north, dimensions in metres.
// The flight loop supplies ground and kerb heights. Boxes here are furniture.
function drawStreet(g) {
  const hits=[], pi=Math.PI;
  const steel='#364851', iron='#293744', grey='#72818a', white='#fbf6df', yellow='#ffbd2d', red='#c63230', blue='#225992', green='#216457', oak='#b67849';
  const box=(...a)=>g.box(...a);
  const hit=(x,y,z,w,h,d,type='street furniture')=>hits.push({x,y,z,w,h,d,type});
  const line=(x,z,w,d,c,y=.006)=>box(x,y,z,w,.006,d,c);
  const cyl=(x,y,z,r,h,c,n=9)=>g.cyl(x,y,z,r,h,c,n);
  const post=(x,z,h,r=.047)=>cyl(x,.15+h/2,z,r,h,steel);
  const shadow=(x,z,w,d)=>box(x,.151,z,w,.005,d,'#a69f94');
  const face=(x,z,s)=>g.push(x,0,z,s*pi/2);
  box(0,-.12,30,58,.22,193,'#859e7e');
  box(0,-.09,30,8.61,.18,173,'#525e67');
  // Interrupted lines and approach zig-zags on both sides of each zebra.
  for(let z=-44;z<=103;z+=4) if(Math.min(Math.abs(z-9),Math.abs(z-55))>8.7)
    line(0,z,.085,1.82,white);
  for(const z of [9,55]) {
    for(let n=-4;n<=4;n++) line(n*.97,z,.48,3.2,white);
    for(const side of [-1,1]){
      line(side*2.13,z+side*3.28,3.96,.19,white);
      for(const x of [0,side*3.93]) for(let n=0;n<4;n++){
        g.push(x,.008,z+side*(2.62+1.48*n),side*(n%2?-1:1)*.278);
        box(0,0,0,.084,.006,1.56,white);g.pop();
      }
      // Studded approach mats and the alternating black and white beacons.
      const bx=side*4.57, bz=z+side*1.98;
      box(side*4.758,.157,z,.896,.009,3.14,'#d7a37c');
      for(let j=-6;j<=6;j++)box(side*4.74,.165,z+j*.224,.665,.01,.017,'#e5ba92');
      cyl(bx,1.416,bz,.064,2.532,iron);
      for(let j=0;j<4;j++)cyl(bx,.481+j*.578,bz,.067,.276,white);
      cyl(bx,.275,bz,.118,.25,iron);
      cyl(bx,2.656,bz,.149,.128,steel);
      g.ball(bx,2.867,bz,.216,.216,.216,'#ffb300',9);
      hit(bx,1.62,bz,.32,2.94,.32,'beacon');
    }
  }
  function tree(x,z,i){
    const h=3.17+(i%3)*.27;
    shadow(x,z,.962,1.34);
    box(x,.16,z,.823,.016,.98,'#68564a');
    cyl(x,h*.5+.14,z,.127,h,'#805239',7);
    g.rod(x,1.89,z,x-.53,h+.232,z+.251,.078,'#78533c',6);
    g.rod(x,1.75,z,x+.49,h+.19,z-.248,.086,'#81573e',6);
    const palette=i%2?['#4e8556','#72a64f','#8ebd64','#9fc966']:['#397761','#578f60','#85b95b','#74a44c'];
    g.ball(x,h+.49,z,1.24,1.28,1.44,palette[0],7);
    g.ball(x-.61,h+.87,z+.318,.973,1.098,1.059,palette[1],7);
    g.ball(x+.545,h+1.004,z-.36,.968,1.121,.942,palette[3],7);
    g.ball(x,h+1.715,z+.22,1.045,.996,1.175,palette[2],7);
    hit(x,h/2+.15,z,.31,h,.31,'tree');
    hit(x,h+.97,z,3.02,3.49,2.83,'canopy');
  }
  function lamp(s,z){
    const x=s*4.604;
    post(x,z,5.65,.069);
    cyl(x,.53,z,.126,.76,steel);
    g.rod(x,5.75,z,x-s*.907,6.1,z,.048,steel,7);
    box(x-s*1.12,6.077,z,.874,.133,.333,iron);
    box(x-s*1.12,6.003,z,.733,.061,.253,'#ffedbf');
    hit(x,2.97,z,.24,5.65,.24,'lamp');
    hit(x-s*.74,5.957,z,1.606,.431,.363,'lamp');
  }
  function bench(s,z){
    const x=s*4.93;
    shadow(x,z,.73,1.939); face(x,z,s);
    for(const i of [-1,1]){
      box(.733*i,.37,0,.073,.449,.522,iron);
      box(.733*i,.746,.249,.068,.818,.064,steel);
      box(.733*i,.76,0,.059,.064,.504,steel);
    }
    for(let j=-1;j<=1;j++){
      box(0,.614,j*.159,1.793,.062,.132,oak);
      box(0,.92+j*.153,.225,1.786,.114,.05,oak);
    }
    g.pop();hit(x,.66,z,.59,1.02,1.8,'bench');
  }
  function bin(s,z){
    const x=s*4.81;
    shadow(x,z,.704,.739);
    cyl(x,.524,z,.277,.751,green);
    cyl(x,.873,z,.281,.072,yellow);
    cyl(x,.965,z,.19,.134,iron);
    cyl(x,1.082,z,.305,.128,green);
    cyl(x,1.164,z,.232,.052,green);
    hit(x,.661,z,.605,1.022,.605,'bin');
  }
  function bicycle(s,z){
    const x=s*4.9;
    face(x,z,s);
    for(const i of [-1,1]){
      const a=i*.56;
      g.rod(a,.485,-.045,a,.485,.036,.33,iron,12);
      g.rod(a,.485,-.048,a,.485,.041,.278,'#b4c8c3',12);
      g.rod(a,.485,-.057,a,.485,.053,.058,steel);
      g.rod(a,.485,0,i*.34,1.066,0,.033,red);
      g.rod(a,.485,0,0,.457,0,.025,red);
      g.rod(0,.457,0,i*.34,1.066,0,.033,red);
    }
    box(0,.945,0,.616,.05,.061,red);
    box(-.34,1.086,0,.243,.055,.137,iron);
    box(.34,1.087,0,.045,.057,.499,iron);
    g.pop();hit(x,.633,z,.502,.965,1.8,'bike');
  }
  for (const s of [-1,1]) {
    box(6.45*s,.062,30,4.3,.176,173,'#d0c9b8');
    box(4.397*s,.074,30,.189,.164,173,'#b2b0a4');
    for(let z=-43;z<=104;z+=2)box(6.454*s,.151,z,4.264,.002,.017,'#b6b4a8');
    for(const x of [5.322,6.889,7.92])box(s*x,.151,30,.013,.002,150,'#b6b4a8');
    // Broken kerb-end paint, parking bay limits and iron drain grilles.
    for(const z of [-24,-12,18,25,36,45,66,78]){
      line(3.51*s,z,1.55,4.12,'#404b52',.002);
      for(const t of [-1,1]){
        line(3.42*s,z+2.488*t,1.676,.074,white);
        line(2.607*s,z+2.22*t,.077,.613,white);
      }
    }
    for(const z of [-34,-6,4,30,50,61,72,94]){
      line(s*4.03,z,.365,.607,iron,.009);
      for(let j=-2;j<=2;j++)line(s*4.03,z+j*.107,.321,.027,grey,.015);
    }
    for(const z of [-38,-32,-19,-3,-1,30,71,87,91,95])
      for (const x of [4.027,4.173])line(s*x,z,.053,1.941,yellow);
    const shift=s<0?0:2;
    [-37,-27,-17,-6,14,21,33,42,60,73,82,94].forEach((z,i)=>tree(s*4.88,z+shift,i+shift));
    for(const z of [-32,-12,4,27,49,68,88])lamp(s,z+shift*.5);
    for(const z of [-21,20,40.6,67,90])bin(s,z+(s<0?-1.25:1.5));
    for(const z of [-9.4,25,64,85.7])bench(s,z);
    bicycle(s,s>0?29.5:-3);
    // Railings interrupted at the zebra approaches.
    for(const z of [-28,35,75]){
      const x=4.49*s;
      for(let k=0;k<=20;k++)post(x,z+.18*k,.94,k%5===0?.039:.017);
      for(const y of [.32,1.068])box(x,y,z+1.805,.088,.061,3.703,steel);
      hit(x,.626,z+1.804,.102,.952,3.729,'railing');
    }
    const x=4.731*s, z=s>0?12.25:29.79;
    post(x,z,2.596);
    g.push(x,2.48,z,s>0?0:pi);
    g.rod(0,0,-.054,0,0,.054,.385,red,20);
    g.rod(0,0,-.056,0,0,.057,.301,white,20);
    g.sign(0,0,-.097,.407,.315,'20',white,iron);g.pop();
    hit(x,1.511,z,.525,2.72,.488,'speed sign');
    // Bus stop flags with timetable cases.
    const bx=s*4.72, bz=s>0?2:46;
    post(bx,bz,3.082,.053);
    g.push(bx,0,bz,s>0?0:pi);
    box(0,2.777,0,.775,.991,.103,red);
    g.sign(0,2.968,-.061,.709,.364,'BUS',red,white);
    g.sign(0,2.531,-.061,.704,.389,'12',white,iron);
    box(0,1.491,-.076,.395,.662,.09,iron);
    box(0,1.493,-.128,.346,.601,.028,white);
    for(let j=0;j<6;j++)box(0,1.726-j*.082,-.149,.271,.012,.011,grey);
    g.pop();hit(bx,1.706,bz,.772,3.11,.339,'bus stop');
    const sz=s>0?39.87:22.86;
    post(bx,sz,2.68);g.push(bx,2.491,sz,s>0?0:pi);
    g.sign(0,0,-.08,.612,.613,'P',blue,white);g.pop();
    hit(bx,1.489,sz,.609,2.68,.221,'parking sign');
  }
  // Cast-iron pillar box opposite the first shops.
  const px=-4.907,pz=1.752;
  cyl(px,.359,pz,.337,.417,iron,14);
  cyl(px,.986,pz,.301,1.024,red,14);
  cyl(px,1.479,pz,.358,.117,red,14);
  cyl(px,1.586,pz,.276,.119,red,14);
  cyl(px,1.667,pz,.181,.05,red,14);
  box(px,1.307,pz-.291,.334,.056,.042,iron);
  box(px,1.026,pz-.302,.187,.298,.032,white);
  hit(px,.921,pz,.732,1.543,.732,'post box');
  for(const z of [-18.07,-17.21,-16.35,31.11,31.87,32.61]){
    const x=(z<0?1:-1)*4.798;
    box(x,.184,z,.361,.07,.361,iron);
    for(let i=0;i<5;i++)cyl(x,.253+i*.096,z,.15-.026*i,.104,i===2?white:'#ec6924',8);
    hit(x,.429,z,.37,.558,.37,'traffic cone');
  }
  for(const z of [-4,22,48,87]){
    cyl(.683,.005,z,.33,.008,iron,16);
    cyl(.683,.012,z,.28,.009,'#566067',16);
    for(let j=-1;j<=1;j++)line(.683+j*.113,z,.044,.369,steel,.021);
  }
  // Two raised residential mews. Keep the pavement continuous at the mouth.
  for(const s of [-1,1]){
    box(s*17.25,.065,30,25.6,.17,9.3,'#c7bda9');
    box(s*17.25,.154,30,25.6,.014,3.6,'#65717b');
    for(let i=0;i<6;i++)box(s*9,.167,28.5+i*.59,.12,.009,.3,white);
    for(const side of [-1,1]){
      const p=s*8.17,r=30+side*2.36;
      post(p,r,2.49);box(p,2.37,r,.255,.81,.33,iron);
      for(let j=0;j<3;j++)g.ball(p+.13*s,2.6-.226*j,r,.08,.084,.082,[red,'#544337','#223333'][j],6);
      hit(p,1.48,r,.49,2.73,.36,'signal');
      for(let j=0;j<3;j++){
        const x=s*(19.25+j*4.5),z=30+side*5.54;
        box(x,2.74,z,4.41,5.48,5.1,j===1?oak:'#ac7362');
        box(x,5.54,z,4.47,.23,5.27,grey);
        box(x,6.15,z,4.13,1.06,3.83,iron);
        box(x-1.15,1.17,z-side*2.56,.94,2.04,.12,side<0?blue:green);
        for(const k of [-1,1])for(const y of [1.55,4.11]){
          if(k===-1&&y<2)continue;
          box(x+k*1.16,y,z-side*2.56,1.26,1.37,.1,white);
          box(x+k*1.16,y,z-side*2.62,1.11,1.22,.1,steel);
        }
        hit(x,3.37,z,4.49,6.74,5.35,'terrace');
      }
    }
  }
  // Background roofline outside the flyable volume. Leave the road mouth open.
  for(const s of [-1,1]) for(let j=-4;j<=4;j++){
    const x=j*5.34, z=30+s*(84+(j*j)%5);
    const h=7+(j*j)%6;
    box(x,h/2,z,5.277,h,6,['#bb9586','#d0b797','#b4b5a8'][Math.abs(j)%3]);
    box(x,h,z,5.375,.352,6.146,steel);
    for(let k=0;k<3;k++)for(let l=0;l<2;l++)
      box(x+(k-1)*1.52,2.78+l*2.551,z-s*3,.858,1.458,.102,'#536d76');
  }
  return hits;
}
