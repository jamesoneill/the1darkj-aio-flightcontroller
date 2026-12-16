// SPDX-License-Identifier: MIT
// Adapted from the original the1darkj WHOOP AIO procedural street exercise.
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const assert = require('node:assert/strict');
const files = ['renderer.js','buildings.js','street.js','actors.js'];
const ctx = vm.createContext({});
for(const f of files) vm.runInContext(fs.readFileSync(path.join(__dirname,f),'utf8'),ctx,{filename:f});
const [Mesh,buildings,street,actors]=vm.runInContext('[Mesh,drawBuildings,drawStreet,drawActors]',ctx);
const geometry=new Mesh(),moving=new Mesh();
const houses=buildings(geometry),props=street(geometry);
function finite(mesh) {
  assert(!mesh.stack.length);
  assert(mesh.length>0 && mesh.length%18===0);
  assert(mesh.data.subarray(0,mesh.length).every(Number.isFinite));
}
finite(geometry);
const overlap=(a,b)=>Math.abs(a.x-b.x)*2<a.w+b.w-1e-6&&Math.abs(a.z-b.z)*2<a.d+b.d-1e-6&&Math.abs(a.y-b.y)*2<a.h+b.h-1e-6;
const kinds=new Set();
let tests=0, people=0, cars=0;
for(let i=0;i<144*60;i++){
  const t=i/60;
  const group=actors(null,t);
  if(i%600===0) {
    moving.clear();
    assert.deepEqual(group,actors(moving,t)); finite(moving);
    assert.deepEqual(group,actors(null,t));
  }
  for (let j=0;j<group.length;j++){
    const b=group[j];kinds.add(b.type);
    assert(b.w>0 && b.h>0 && b.d>0);
    if(b.type==='pedestrian')people++;else cars++;
    assert([b.x,b.y,b.z,b.w,b.h,b.d].every(Number.isFinite));
    for(let k=j+1;k<group.length;k++)assert(!overlap(b,group[k]));
    for(const other of props)assert(!overlap(b,other));
    for(const other of houses)assert(!overlap(b,other));
    tests++;
  }
}
assert(people>0&&cars>0);
for(const type of ['bus','cyclist','pedestrian'])assert(kinds.has(type),type);
console.log('PASS. Scene geometry and deterministic actor samples. Static triangles',geometry.vertices/3);
console.log('Building boxes',houses.length,'street boxes',props.length,'actor samples',tests,'at 60 Hz for 144 s.');
console.log('Sampled actor boxes do not intersect other actors, furniture or buildings. No browser, flight dynamics or hardware tested.');
