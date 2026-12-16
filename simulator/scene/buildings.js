// SPDX-License-Identifier: MIT
// Adapted from the original the1darkj WHOOP AIO procedural street exercise.
// Harbourside terraces. Distances are in metres. Shop-local +Z goes indoors.
// Collision envelopes include canopies and hanging signs, not individual panes.
function drawBuildings(g) {
  const hits = [];
  const cream='#fff2d5', chalk='#fff9e9', stone='#d4c4ab', dark='#213a46', iron='#2e434c';
  const red='#b94437', pine='#185d54', gold='#f4b347', teal='#157c87', blue='#234d73', plum='#763949';
  const buff='#f3d39c', mint='#b3d7c4', coral='#e99b81', sky='#b2d0e0', brick='#bd7055', peach='#f5c19f';
  const glass=['#527984','#53768b','#385867','#426977','#32606f','#638389','#dfac6d'];
  const slate=['#485867','#665c5d','#405461','#965947','#574f54'];
  // width, trade, wall, fascia, upper floors, architectural style, canopy, blade sign
  const frontages=[
    [[9,'PRINTS',sky,blue,2,'bay',0,''],
     [10,'SEAGLASS',cream,pine,2,'cornice',1,'ART'],
     [8,'THE BUOY',brick,plum,1,'dormer',0,'INN'],
     [9,'JEWELS',mint,dark,2,'parapet',0,''],
     [9.5,'BLOOM',peach,pine,2,'bay',1,''],
     [9,'SALT CAFE',buff,red,2,'dormer',1,'CAFE'],
     [8.5,'BLUE FIN',mint,blue,1,'bay',0,'FISH'],
     [12,'MARINA',cream,teal,3,'deco',0,''],
     [10,'STUDIO',sky,blue,2,'cornice',0,''],
     [8,'DELI',brick,pine,1,'gable',1,''],
     [8,'SCOOPS',peach,red,2,'bay',1,'ICE'],
     [11,'THE MOORINGS',cream,blue,3,'parapet',0,'INN'],
     [8,'DOGS',mint,teal,1,'dormer',0,''],
     [10,'POST',coral,red,2,'cornice',0,''],
     [10,'QUAY',sky,dark,2,'gable',1,'']],
    [[8,'WATCHES',brick,pine,2,'dormer',0,''],
     [11,'SUN BEAM',cream,red,2,'deco',0,''],
     [9,'PORT',mint,dark,1,'bay',0,'BAR'],
     [10,'SAILMAKER',buff,blue,2,'gable',0,''],
     [8,'RECORDS',sky,plum,2,'cornice',1,''],
     [10,'TIDE BOOKS',coral,pine,2,'bay',1,'BOOKS'],
     [9.5,'WHEELERS',cream,red,2,'parapet',0,''],
     [10,'FLIGHT LAB',sky,dark,2,'deco',0,'AIO'],
     [7.5,'BAKE',buff,plum,1,'dormer',1,''],
     [9,'FISH BAR',brick,teal,2,'gable',0,'FISH'],
     [11,'SUN HOUSE',cream,blue,3,'bay',0,''],
     [9,'BAYSIDE',mint,pine,2,'parapet',1,'TEA'],
     [9,'GALLERY',peach,plum,1,'dormer',0,''],
     [9,'PIES',sky,red,2,'bay',1,''],
     [11,'ANCHOR',brick,blue,2,'cornice',0,'INN']]
  ];
  const box=(...a)=>g.box(...a);
  for (let side=0;side<2;side++) {
    const s=side?1:-1;
    let end=-40;
    for (let i=0;i<frontages[side].length;i++) {
      const [width,name,wall,paint,floors,style,canopy,blade]=frontages[side][i];
      const id=i+17*side, mid=end+width/2, w=width-.028, e=w/2;
      end+=width;
      if(i===7) continue; // raised side streets at the central junction
      const ornate=mid>=-5 && mid<75, deco=style==='deco', bay=style==='bay';
      const trim=wall===cream?'#f5d5ab':cream;
      const pane=glass[(id*3+1)%6], roof=slate[(id*3+2)%slate.length];
      const level=2.84+(id%3)*.113, h=3.98+floors*level;
      const depth=8+.25*(id%4);
      g.push(8.6*s,0,mid,s*Math.PI/2);
      function solid(x,y,z,a,b,c) {
        hits.push({x:s*(8.6+z), y, z:mid-s*x, w:c, h:b, d:a, type:'building'});
      }
      // A slender party wall closes the seam, while the coloured faces stay distinct.
      box(0,h/2,depth/2,w,h,depth,wall);
      if(i)box(s*width/2,1.76,3.67,.048,3.52,7.32,stone);
      solid(0,h/2,depth/2-.145,width,h+.04,depth+.29);
      box(0,3.86,-.135,w+.014,.19,.45,trim);
      box(0,3.71,-.1,w,.115,.27,stone);
      box(0,h-.085,-.035,w,.16,.32,stone);
      box(0,h+.035,-.07,w,.13,.415,trim);
      const darkGlass='#263f49';
      // Traditional shop fronts. The entrance is set back between two display cases.
      const door=(id%3-1)*1.13;
      box(0,1.91,-.043,w-.28,3.52,.125,paint);
      box(0,.235,-.122,w-.32,.2,.23,stone);
      box(door,.22,-.282,1.42,.16,.51,trim);
      solid(door,.22,-.3,1.42,.16,.5);
      box(door,1.563,-.112,1.2,2.575,.07,iron);
      box(door,1.51,-.168,1.065,2.41,.055,paint);
      box(door,1.777,-.207,.862,1.5,.029,pane);
      box(door,.698,-.209,.85,.46,.026,darkGlass);
      box(door+.39,1.223,-.252,.047,.24,.06,gold);
      box(door,2.616,-.2,.862,.105,.038,cream);
      for(const dir of [-1,1]) {
        const near=door+dir*.683,far=(e-.385)*dir;
        const x=(near+far)/2, a=Math.abs(far-near);
        box(x,1.728,-.125,a,2.116,.08,darkGlass);
        box(x,1.798,-.17,a-.145,1.86,.02,pane);
        box(x,2.514,-.186,a-.165,.32,.02,id%2?'#abc2bb':'#9fbcc5');
        box(x,2.335,-.206,a,.069,.067,paint);
        box(x,.74,-.19,a,.13,.15,trim);
        box(x,.46,-.173,a-.08,.22,.08,paint);
        for(let j=1;j<a/1.32;j++)
          box(near+dir*a*j/Math.ceil(a/1.32),1.754,-.218,.065,1.91,.063,paint);
        const piers=[(e-.245)*dir,near];
        for (const pos of piers) {
          box(pos,1.655,-.163,.186,2.835,.185,paint);
          box(pos,2.83,-.179,.28,.16,.233,trim);
          box(pos,.392,-.183,.265,.337,.222,stone);
        }
        if (ornate) {
          // Books, prints and stand displays are layered between the frame and the glass.
          if (name==='TIDE BOOKS'||name==='RECORDS'||name==='GALLERY') {
            for(let shelf=0;shelf<2;shelf++){
              box(x,.966+shelf*.438,-.202,a*.81,.063,.035,stone);
              for(let n=0;n<11;n++){
                const bh=.167+((6*n+id+shelf)%5)*.039;
                box(x+(n-5)*a*.07,.998+shelf*.438+bh/2,-.196,
                    a*.055,bh,.019,[red,teal,cream,gold,plum][(shelf+n+id)%5]);
              }
            }
          } else {
            for(const k of [-1,1]){
              const pos=x+k*a*.185;
              box(pos,1.06,-.2,a*.29,.38,.028,id%3?trim:stone);
              box(pos,1.382,-.192,a*.215,.28,.02,k<0?gold:peach);
              box(pos,1.41,-.209,a*.145,.05,.012,paint);
            }
          }
          if(name==='SALT CAFE'||name==='SCOOPS'||name==='FLIGHT LAB'){
            g.sign(x,1.977,-.265,1.02,.334,name==='FLIGHT LAB'?'REV B0':'OPEN',cream,paint);
          }
        }
      }
      // Wide fascia with stone edging. g.sign faces out, along local -Z.
      box(0,3.266,-.17,w-.377,.823,.19,paint);
      const textW=Math.min(w-1, Math.max(2.2,name.length*.58));
      g.sign(0,3.288,-.263,textW,.612,name,paint,name==='FLIGHT LAB'?gold:chalk);
      for(const a of [-1,1])box(a*(e-.443),3.253,-.282,.065,.537,.059,cream);
      if(canopy){
        const span=w-1.022, count=2*Math.floor(span/.946)+1;
        g.push(0,2.736,-.76,0,-.276,0);
        for(let j=0;j<count;j++)
          box(span*((j+.5)/count-.5),0,0,span/count,.063,1.12,j%2?chalk:paint);
        g.pop();
        for(let j=0;j<count;j++)
          box(span*((j+.5)/count-.5),2.498,-1.285,span/count,j%2?.183:.211,.053,j%2?chalk:paint);
        for(const a of [-1,1])g.rod(a*span*.47,2.322,-.18,a*span*.47,2.556,-1.25,.023,iron,5);
        solid(0,2.622,-.769,span,.593,1.134);
      }
      if(blade) {
        // The cafe and bookshop form visible landmarks from the starting position.
        const bx=i===5 ? -s*.43 : s*(e-.8);
        box(bx,3.724,-.816,.085,.075,1.24,iron);
        box(bx,3.208,-.867,.126,.746,1.115,cream);
        for(const k of [-1,1]){
          box(bx,3.596,-.867+k*.36,.041,.236,.038,iron);
          g.push(bx+k*.078,3.21,-.867,-k*Math.PI/2);
          g.sign(0,0,0,1.064,.644,blade,paint,cream);
          g.pop();
        }
        solid(bx,3.291,-.81,.235,.955,1.26);
      }
      // Upper storeys, reflecting panes, boxed bays, quoins and flower troughs.
      const cols=width>10.4?4:width<8.6?2:3;
      const colSize=(w-.68)/cols;
      for (let floor=0;floor<floors;floor++) {
        const y=3.93+level*(floor+.47);
        if(floor && (deco||id%3===1))box(0,y-.45*level,-.063,w,.079,.198,trim);
        for(let j=0;j<cols;j++){
          const wx=colSize*(j-(cols-1)*.5);
          const a=deco?colSize*.798:Math.min(1.64,colSize*.548);
          const b=deco?1.4:floor===0?1.886:1.628;
          const project=bay && (j===0||j===cols-1) && floor===0;
          const offset=project?.612:0;
          if(project) {
            box(wx,y,-.32,a+.296,b+.25,.64,trim);
            for(const k of [-1,1])
              box(wx+k*(a*.5+.154),y,-.36,.037,b-.09,.397,pane);
            box(wx,y+b*.5+.19,-.41,a+.54,.135,.845,iron);
            solid(wx,y,-.435,a+.54,b+.51,.87);
          }
          g.push(wx,y,-offset);
          box(0,0,-.048,a+.175,b+.155,.119,trim);
          box(0,0,-.118,a,b,.045,dark);
          box(0,0,-.153,a-.136,b-.12,.046,glass[(id+floor*3+j)%7]);
          if(ornate)box(0,b*.245,-.18,a-.14,b*.39,.018,'#8eafb8');
          box(0,b*.033,-.192,a,.067,.036,chalk);
          box(0,0,-.196,.065,b,.034,chalk);
          if (deco) for (const k of [-1,1]) box(k*a*.266,0,-.2,.046,b,.044,trim);
          box(0,-b/2-.082,-.138,a+.36,.11,.272,cream);
          if(ornate&&!deco)box(0,b/2+.099,-.118,a+.3,.141,.172,trim);
          if(ornate && floor===0 && ((j+id)%4===1 || name==='SALT CAFE')){
            box(0,-b*.5+.024,-.259,a*.865,.196,.163,'#a65638');
            for(let n=-2;n<=2;n++){
              box(n*a*.145,-b*.5+.173+Math.abs(n)*.027,-.263,a*.169,.185,.159,n%2?'#4e884c':'#356248');
              box(n*a*.145,-b*.5+.274+Math.abs(n)*.027,-.279,.084,.072,.093,n%2?'#fff0cc':'#f36c5f');
            }
          }
          g.pop();
        }
      }
      // Stone bands, eaves, drains and occasional Regency ironwork.
      if (ornate) {
        box(e-.122,(h+3.92)/2,-.171,.079,h-3.92,.086,iron);
        if (style==='cornice'||style==='parapet'||name==='SALT CAFE'){
          for(const k of [-1,1])
            for(let q=0;q<Math.floor((h-4)/.48);q++)
              box(k*(e-.252),4.22+q*.48,-.059,q%2?.327:.47,.422,.12,trim);
        }
        if(style==='cornice'||name==='THE MOORINGS'){
          box(0,4.334,-.388,w-.63,.114,.8,trim);
          box(0,5.009,-.781,w-.642,.05,.05,iron);
          const n=Math.ceil(w/.229);
          for (let j=0;j<=n;j++)
            box((j/n-.5)*(w-.675),4.681,-.781,.027,.671,.031,iron);
          solid(0,4.65,-.391,w-.605,.762,.806);
        }
      }
      if (deco||style==='parapet'||style==='cornice'){
        box(0,h+.045,depth/2,w-.176,.166,depth-.1,roof);
        box(0,h+.312,.028,w,.542,.366,wall);
        box(0,h+.611,.024,w+.015,.116,.447,trim);
        const cap=deco?1.305:.762;
        box(0,h+.674,-.017,w*.58,cap,.359,wall);
        box(0,h+.674+cap/2,-.028,w*.59,.134,.438,deco?paint:trim);
        solid(0,h+.339,.017,w,.686,.409);
        solid(0,h+.745,-.039,w*.597,cap+.102,.444);
        if(deco){
          for (const k of [-1,1]){
            box(k*(e-.34),(h+4.475)/2,-.134,.308,h-3.27,.336,trim);
            for(let j=0;j<3;j++)
              box(k*w*.37,h+.223+j*.126,-.178,w*.19,.057,.121,paint);
          }
          for(let j=-2;j<=2;j++)box(.283*j,h+.806,-.265,.103,.97-.171*Math.abs(j),.16,paint);
          if (name==='MARINA'){
            // Street clock on the hotel's exposed end wall above the fish shop.
            const clockY=h-2.55;
            g.push(s*(e+.06),clockY,2.12,-s*Math.PI/2);
            g.rod(0,0,-.09,0,0,.061,1.42,paint,24);
            g.rod(0,0,-.129,0,0,-.088,1.251,trim,24);
            for(let hour=0;hour<12;hour++){
              g.push(0,0,-.155,0,0,hour*Math.PI/6);
              box(0,1.044,0,.084,.232,.042,dark);g.pop();
            }
            g.rod(0,0,-.193,-.552,.353,-.193,.075,dark,7);
            g.rod(0,0,-.193,.768,.453,-.193,.054,dark,7);
            g.rod(0,0,-.273,0,0,-.156,.111,red,10);
            g.pop();
            solid(s*(e+.16),clockY,2.12,.35,2.84,2.84);
            // A vertical fin on the hotel faces approaching visitors along the road.
            box(0,7.388,-.795,.224,6.572,1.15,paint);
            solid(0,7.388,-.795,.36,6.592,1.19);
            for(const k of [-1,1]){
              g.push(k*.138,7.39,-.795,-k*Math.PI/2);
              for(let j=0;j<5;j++)g.sign(0,(2-j)*1.173,0,.836,.962,'HOTEL'[j],paint,cream);
              g.pop();
            }
          }
        }
      } else {
        const rise=1.542+(id%4)*.226, run=depth/2, angle=Math.atan2(rise,run);
        // A half-pitch on each side, with small stepped fill behind the gable ends.
        for (let j=0;j<6;j++)box(0,h+rise*(j+.43)/6,run,w-.094,rise/6+.028,depth*(1-(j+.753)/6),wall);
        for (const k of [-1,1]) {
          g.push(0,h+rise/2,run+k*run/2,0,k*angle);
          box(0,0,0,w+.02,.203,Math.hypot(run,rise)+.29,roof);
          g.pop();
        }
        box(0,h+rise+.051,run,w+.014,.183,.23,iron);
        for(let j=0;j<3;j++)solid(0,h+rise*(j+.5)/3,run,w+.02,rise/3+.256,depth*(1-j/3)+.275);
        if (style==='dormer'||name==='TIDE BOOKS'){
          for (const k of [-1,1]){
            const x=k*w*.214;
            box(x,h+.701,1.209,1.441,1.452,1.432,trim);
            box(x,h+.925,.447,1.108,.815,.101,pane);
            box(x,h+.925,.383,.05,.827,.046,cream);
            box(x,h+1.46,1.09,1.614,.155,1.642,iron);
            solid(x,h+.795,1.11,1.614,1.565,1.661);
          }
        }
        if(style==='gable'){
          for(let j=0;j<11;j++)
            box(0,h+(j+.5)*.146,-.058,(11-j)*.31,.149,.281,wall);
          for(const k of [-1,1]) {
            g.push(k*.907,h+.856,-.117,0,0,-k*.738);
            box(0,0,0,2.551,.146,.398,trim);g.pop();
          }
          box(0,h+.524,-.231,.57,.57,.103,iron);
          solid(0,h+.79,-.018,3.502,1.746,.468);
        }
      }
      if (!deco) {
        const chimney=style==='cornice'||style==='parapet'?1.33:2.681;
        const cx=(id%2?1:-1)*(e-.773);
        box(cx,h+chimney/2,depth*.444,.912,chimney,.761,brick);
        box(cx,h+chimney,depth*.444,1.065,.164,.911,stone);
        for(const k of [-1,1])g.cyl(cx+k*.246,h+chimney+.264,depth*.444,.142,.392,'#ac5b3d',7);
        solid(cx,h+(chimney+.474)/2,depth*.444,1.067,chimney+.474,.913);
      }
      g.pop();
    }
  }
  return hits;
}
