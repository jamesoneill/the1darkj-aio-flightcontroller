// SPDX-License-Identifier: MIT
// Adapted from the original the1darkj WHOOP AIO procedural street exercise.
/* Offline street scene. Metres, Y up, +Z forward. Mesh geometry and face
   lighting are baked on the CPU, so the static scene is uploaded only once. */
class Mesh {
  constructor(){
    this.data=new Float32Array(65536);
    this.stack=[]; this.colours=new Map();
    this.clear();
  }
  clear(){this.length=0;this.stack.length=0;this.m=[1,0,0,0,1,0,0,0,1,0,0,0];return this}
  get vertices(){return this.length/6}
  static basis(yaw=0,pitch=0,roll=0){
    const a=Math.cos(yaw),b=Math.sin(yaw),c=Math.cos(pitch),d=Math.sin(pitch),
          e=Math.cos(roll),f=Math.sin(roll);
    // Columns of Ry * Rx * Rz.
    return [a*e+b*d*f,c*f,-b*e+a*d*f, -a*f+b*d*e,c*e,b*f+a*d*e, b*c,-d,a*c];
  }
  point(x,y,z){
    const m=this.m;
    return [m[0]*x+m[3]*y+m[6]*z+m[9],m[1]*x+m[4]*y+m[7]*z+m[10],m[2]*x+m[5]*y+m[8]*z+m[11]];
  }
  push(x,y,z,yaw=0,pitch=0,roll=0){
    const m=this.m, r=Mesh.basis(yaw,pitch,roll);
    this.stack.push(m);
    for(let i=0;i<9;i+=3){
      const a=r[i],b=r[i+1],c=r[i+2];
      for(let j=0;j<3;j++)r[i+j]=m[j]*a+m[j+3]*b+m[j+6]*c;
    }
    this.m=r.concat(this.point(x,y,z));
  }
  pop(){if(!this.stack.length)throw Error('Unbalanced mesh transform');this.m=this.stack.pop()}
  rgb(hex){
    if(!this.colours.has(hex)){
      const c=parseInt(hex.slice(1),16);
      this.colours.set(hex,[(c>>16)/255,((c>>8)&255)/255,(c&255)/255]);
    }
    return this.colours.get(hex);
  }
  // Convex solids. Choose the outward normal independently of winding.
  face(o,base,a,b,c,d=null){
    const ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2], vx=c[0]-a[0],vy=c[1]-a[1],vz=c[2]-a[2];
    let x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx;
    let n=Math.sqrt(x*x+y*y+z*z);
    if(!n)return;
    if((a[0]-o[0])*x+(a[1]-o[1])*y+(a[2]-o[2])*z<0)n=-n;
    x/=n;y/=n;z/=n;
    const sun=Math.max(0,-.50*x+.77*y-.39*z), ambient=.73+.115*y;
    const R=base[0]*(ambient+.34*sun),G=base[1]*(ambient+.04+.27*sun),B=base[2]*(ambient+.092+.18*sun);
    let i=this.length;
    if(i+36>this.data.length){
      const bigger=new Float32Array(this.data.length*2);bigger.set(this.data);this.data=bigger;
    }
    const buf=this.data;
    for(let k=0;k<(d?6:3);k++){
      const p=k===0||k===3?a:k===1?b:k===5?d:c;
      buf[i++]=p[0];buf[i++]=p[1];buf[i++]=p[2];buf[i++]=R;buf[i++]=G;buf[i++]=B;
    }
    this.length=i;
  }
  box(x,y,z,w,h,d,col){
    const o=this.point(x,y,z),base=this.rgb(col),u=w/2,v=h/2,l=d/2;
    const a=this.point(x-u,y-v,z-l),b=this.point(x+u,y-v,z-l),c=this.point(x+u,y+v,z-l),f=this.point(x-u,y+v,z-l),
          A=this.point(x-u,y-v,z+l),B=this.point(x+u,y-v,z+l),C=this.point(x+u,y+v,z+l),F=this.point(x-u,y+v,z+l);
    this.face(o,base,a,b,c,f);this.face(o,base,A,B,C,F);
    this.face(o,base,a,f,F,A);this.face(o,base,b,c,C,B);
    this.face(o,base,f,c,C,F);this.face(o,base,a,b,B,A);
  }
  cyl(x,y,z,r,h,col,sides=10){this.rod(x,y-h/2,z,x,y+h/2,z,r,col,sides)}
  rod(x,y,z,X,Y,Z,r,col,sides=7){
    const a=this.point(x,y,z),b=this.point(X,Y,Z),base=this.rgb(col);
    let dx=b[0]-a[0],dy=b[1]-a[1],dz=b[2]-a[2];
    const m=Math.hypot(dx,dy,dz);if(m<1e-8)return;
    const o=[a[0]+dx*.5,a[1]+dy*.5,a[2]+dz*.5];
    dx/=m;dy/=m;dz/=m;
    const len=Math.hypot(dx,dz),u=len>1e-7?[-dz/len,0,dx/len]:[1,0,0],
          v=[dy*u[2],dz*u[0]-dx*u[2],-dy*u[0]];
    let prev,next;
    for(let i=0;i<=sides;i++){
      const angle=i*2*Math.PI/sides,s=r*Math.sin(angle),c=r*Math.cos(angle);
      const px=u[0]*c+v[0]*s,py=v[1]*s,pz=u[2]*c+v[2]*s;
      const p=[a[0]+px,a[1]+py,a[2]+pz],q=[b[0]+px,b[1]+py,b[2]+pz];
      if(i){
        this.face(o,base,prev,p,q,next);
        this.face(o,base,a,p,prev);this.face(o,base,b,q,next);
      }
      prev=p;next=q;
    }
  }
  ball(x,y,z,rx,ry,rz,col,segments=8){
    const base=this.rgb(col),o=this.point(x,y,z),n=Math.max(3,Math.ceil(segments/2));
    let row;
    for(let j=0;j<=n;j++){
      const theta=(j/n-.5)*Math.PI, s=Math.sin(theta),c=j===0||j===n?0:Math.cos(theta);
      const next=[];
      for(let i=0;i<segments;i++){
        const angle=i*2*Math.PI/segments;
        next.push(this.point(x+rx*c*Math.cos(angle),y+ry*s,z+rz*c*Math.sin(angle)));
      }
      if(j)for(let i=0;i<segments;i++){
        const k=(i+1)%segments;
        if(j===1)this.face(o,base,row[i],next[i],next[k]);
        else if(j===n)this.face(o,base,row[i],row[k],next[i]);
        else this.face(o,base,row[i],row[k],next[k],next[i]);
      }
      row=next;
    }
  }
  sign(x,y,z,w,h,text,bg,ink){
    this.box(x,y,z,w,h,.08,bg);
    const str=String(text).toUpperCase(),step=Math.min(.84*w/(str.length*6-1),.76*h/7);
    const left=x-step*(str.length*6-1)/2, base=this.rgb(ink),o=this.point(x,y,z);
    const at=(u,v)=>this.point(left+step*u,y+(3.5-v)*step,z-.047);
    for(let i=0;i<str.length;i++){
      const letter=Mesh.font[str[i]];if(!letter)continue;
      for(let j=0;j<7;j++){
        const bits=letter[j];
        for(let k=0;k<5;k++)if(bits&(16>>k)){
          const u=6*i+k;
          while(k<4&&(bits&(8>>k)))k++;
          const end=6*i+k+1;
          this.face(o,base,at(u,j),at(end,j),at(end,j+1),at(u,j+1));
        }
      }
    }
  }
}
Mesh.font={
  A:[14,17,17,31,17,17,17],B:[30,17,17,30,17,17,30],C:[15,16,16,16,16,16,15],D:[30,17,17,17,17,17,30],
  E:[31,16,16,30,16,16,31],F:[31,16,16,30,16,16,16],G:[15,16,16,23,17,17,14],H:[17,17,17,31,17,17,17],
  I:[31,4,4,4,4,4,31],J:[7,2,2,2,2,18,12],K:[17,18,20,24,20,18,17],L:[16,16,16,16,16,16,31],
  M:[17,27,21,21,17,17,17],N:[17,25,25,21,19,19,17],O:[14,17,17,17,17,17,14],P:[30,17,17,30,16,16,16],
  Q:[14,17,17,17,21,18,13],R:[30,17,17,30,20,18,17],S:[15,16,16,14,1,1,30],T:[31,4,4,4,4,4,4],
  U:[17,17,17,17,17,17,14],V:[17,17,17,17,17,10,4],W:[17,17,17,21,21,21,10],X:[17,17,10,4,10,17,17],
  Y:[17,17,10,4,4,4,4],Z:[31,1,2,4,8,16,31],0:[14,17,19,21,25,17,14],1:[4,12,4,4,4,4,14],
  2:[14,17,1,2,4,8,31],3:[30,1,1,14,1,1,30],4:[2,6,10,18,31,2,2],5:[31,16,16,30,1,1,30],
  6:[14,16,16,30,17,17,14],7:[31,1,2,4,8,8,8],8:[14,17,17,14,17,17,14],9:[14,17,17,15,1,1,14],
  '-':[0,0,0,31,0,0,0],'.':[0,0,0,0,0,6,6],'&':[12,18,20,8,21,18,13],'/':[1,1,2,4,8,16,16]
};

// Keep the original draw order. Reject only batches wholly outside one plane.
// The collision world and deterministic simulation never consume this list.
function meshBatches(mesh){
  const batches=[],stride=96*3;
  for(let start=0;start<mesh.vertices;start+=stride){
    const end=Math.min(start+stride,mesh.vertices),lo=[Infinity,Infinity,Infinity],hi=lo.map(x=>-x);
    for(let i=start*6;i<end*6;i+=6)for(let j=0;j<3;j++){
      lo[j]=Math.min(lo[j],mesh.data[i+j]);hi[j]=Math.max(hi[j],mesh.data[i+j]);
    }
    batches.push({start,end,centre:lo.map((v,i)=>(hi[i]+v)/2),half:lo.map((v,i)=>(hi[i]-v)/2)});
  }
  return batches;
}
function visibleBatches(batches,eye,basis,horizontal,vertical){
  const planes=[];
  for(const [axis,f] of [[0,horizontal],[3,vertical]])for(const sign of [-1,1])
    planes.push([0,1,2].map(i=>f*basis[i+6]+sign*basis[i+axis]));
  const ranges=[];
  for(const {start,end,centre,half} of batches){
    const x=centre[0]-eye.x,y=centre[1]-eye.y,z=centre[2]-eye.z;
    if(planes.some(([a,b,c])=>a*x+b*y+c*z+Math.abs(a)*half[0]+Math.abs(b)*half[1]+Math.abs(c)*half[2]<-0.001))continue;
    const prev=ranges.at(-1);
    if(prev&&prev.end===start)prev.end=end;
    else ranges.push({start,end});
  }
  return ranges;
}

class Renderer {
  constructor(canvas,staticMesh){
    const gl=this.gl=canvas.getContext('webgl',{antialias:false,alpha:false});
    if(!gl)throw Error('WebGL is unavailable. Enable hardware acceleration in your browser.');
    function program(vert,frag){
      const p=gl.createProgram();
      for(const [type,src] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,frag]]){
        const s=gl.createShader(type);
        gl.shaderSource(s,src);gl.compileShader(s);
        if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
        gl.attachShader(p,s);gl.deleteShader(s);
      }
      gl.bindAttribLocation(p,0,'pos');gl.bindAttribLocation(p,1,'colour');
      gl.linkProgram(p);
      if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
      return {p,basis:gl.getUniformLocation(p,'basis'),eye:gl.getUniformLocation(p,'eye'),field:gl.getUniformLocation(p,'field')};
    }
    this.sky=program(`
      attribute vec2 pos;
      uniform mat3 basis;
      uniform vec2 field;
      varying mediump vec3 ray;
      void main(){ray=basis*vec3(pos*field,1.0);gl_Position=vec4(pos,0.0,1.0);}`,`
      precision mediump float;
      varying mediump vec3 ray;
      void main(){
        vec3 view=normalize(ray);
        float h=smoothstep(-0.03,0.95,view.y);
        vec3 sky=mix(vec3(.875,.924,.935),vec3(.23,.58,.86),sqrt(h));
        float glow=clamp(dot(view,normalize(vec3(-.50,.77,-.39))),0.0,1.0);
        gl_FragColor=vec4(sky+vec3(1.0,.86,.53)*(.26*pow(glow,18.0)+.67*smoothstep(.998,.999,glow)),1.0);
      }`);
    this.solid=program(`
      attribute vec3 pos,colour;
      uniform mat3 basis;
      uniform vec2 field;
      uniform vec3 eye;
      varying mediump vec3 rgb;
      varying mediump vec3 delta;
      void main(){
        vec3 v=(pos-eye)*basis;
        gl_Position=vec4(v.xy/field,1.00043253*v.z-.0800173,v.z);
        rgb=colour; delta=v*0.012;
      }`,`
      precision mediump float;
      varying mediump vec3 rgb;
      varying mediump vec3 delta;
      void main(){
        float haze=1.0-exp(-dot(delta,delta));
        gl_FragColor=vec4(mix(rgb,vec3(.875,.924,.935),haze),1.);
      }`);
    this.back=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.back);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
    this.map=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,this.map);
    gl.bufferData(gl.ARRAY_BUFFER,staticMesh.data.subarray(0,staticMesh.length),gl.STATIC_DRAW);
    this.batches=meshBatches(staticMesh);this.total=staticMesh.vertices;this.live=gl.createBuffer();
  }
  draw(mesh,cam){
    const gl=this.gl,w=gl.drawingBufferWidth,h=gl.drawingBufferHeight;
    if(!w||!h)return;
    if(mesh.stack.length || ![cam.x,cam.y,cam.z,cam.yaw,cam.pitch,cam.roll].every(Number.isFinite))
      throw Error('Invalid camera or unbalanced model transform');
    const basis=Mesh.basis(cam.yaw,cam.pitch,cam.roll);
    const f=.638*Math.max(1,1.1*h/w);
    function use(p){
      gl.useProgram(p.p);
      gl.uniformMatrix3fv(p.basis,false,basis);
      gl.uniform2f(p.field,f*w/h,f);
    }
    gl.viewport(0,0,w,h);
    gl.disable(gl.CULL_FACE);gl.disable(gl.DEPTH_TEST);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    use(this.sky);
    gl.enableVertexAttribArray(0);gl.disableVertexAttribArray(1);
    gl.bindBuffer(gl.ARRAY_BUFFER,this.back);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
    gl.drawArrays(gl.TRIANGLES,0,3);
    use(this.solid);
    gl.uniform3f(this.solid.eye,cam.x,cam.y,cam.z);
    gl.enable(gl.DEPTH_TEST);gl.enableVertexAttribArray(1);
    function render(buf,n,dynamic){
      if(!n)return;
      gl.bindBuffer(gl.ARRAY_BUFFER,buf);
      if(dynamic)gl.bufferData(gl.ARRAY_BUFFER,dynamic,gl.STREAM_DRAW);
      gl.vertexAttribPointer(0,3,gl.FLOAT,false,24,0);gl.vertexAttribPointer(1,3,gl.FLOAT,false,24,12);
      if(dynamic)gl.drawArrays(gl.TRIANGLES,0,n);
      else for(const batch of visibleBatches(batches,cam,basis,f*w/h,f))
        gl.drawArrays(gl.TRIANGLES,batch.start,batch.end-batch.start);
    }
    const batches=this.batches;
    render(this.map,this.total);
    render(this.live,mesh.vertices,mesh.data.subarray(0,mesh.length));
  }
}
