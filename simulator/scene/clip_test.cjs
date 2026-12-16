const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const context=vm.createContext({});
for(const name of ['renderer','buildings','street','actors','world'])
 vm.runInContext(fs.readFileSync(path.join(__dirname,name+'.js'),'utf8'),context);
const {g,batches,visible,basis}=vm.runInContext('(()=>{const g=makeStreet().g;return {g,batches:meshBatches(g),visible:visibleBatches,basis:Mesh.basis}})()',context);
let omitted=0;
for(let p=0;p<12;p++){
 const eye={x:(p%4)*3-5,y:1.4+p,z:2*p}, b=basis(.63*p,.2*p-.7,.12*p);
 const f=.638, w=p%2?1.2:.5;
 const kept=new Uint8Array(g.vertices);
 for(const {start,end} of visible(batches,eye,b,w,f))kept.fill(1,start,end);
 for(const {start,end} of batches){
   if(kept[start])continue;
   omitted+=end-start;
   let rejected=15;
   for(let i=start*6;i<end*6;i+=6){
     const x=g.data[i]-eye.x,y=g.data[i+1]-eye.y,z=g.data[i+2]-eye.z;
     const tx=x*b[0]+y*b[1]+z*b[2],ty=x*b[3]+y*b[4]+z*b[5],tz=x*b[6]+y*b[7]+z*b[8];
     rejected&=(tx>w*tz)|((tx< -w*tz)<<1)|((ty>f*tz)<<2)|((ty< -f*tz)<<3);
   }
   assert(rejected,'removed a visible or intersecting batch');
 }
}
assert(omitted>0);
console.log('PASS 12 camera poses, discarded',omitted,'of',12*g.vertices,'static vertex submissions');
