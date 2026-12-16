// Differential check against independent per-pixel math on generated images.
'use strict';
require('./vision.js');
const assert=require('node:assert/strict');
const mod=new WebAssembly.Module(Buffer.from(globalThis.NuronVision,'base64'));
assert.deepEqual(WebAssembly.Module.imports(mod),[]);
const v=new WebAssembly.Instance(mod).exports;
const size=88*54;
const raw=new Uint8Array(v.memory.buffer,v.samples(),size);
const edge=new Uint8Array(v.memory.buffer,v.edges_out(),size);
let seed=117;
for(let frame=0;frame<128;frame++){
  let luma=0,x=0,y=0;
  for(let j=0;j<size;j++){
    seed=(Math.imul(1664525,seed)+1013904223)>>>0;
    raw[j]=frame===0?0:frame===1?255:frame===2?(j%2)*255:seed>>>24;
  }
  assert.equal(v.inspect(size),1);
  for(let i=0;i<size;i++){
    const dx=Math.abs(raw[i]-raw[i-(i%88===0?0:1)]);
    const dy=Math.abs(raw[i]-raw[i-(i<88?0:88)]);
    assert.equal(edge[i],Math.min(255,dx+dy));
    luma+=raw[i];x+=dx;y+=dy;
  }
  assert.deepEqual([v.light(),v.across(),v.down()],[luma,x,y]);
  assert.equal(v.inspect(frame%2?size-1:size+1),0);
  assert.deepEqual([v.light(),v.across(),v.down()],[0,0,0]);
}
console.log('PASS N657 vision C/Wasm, 128 crops, 608256 pixels, truncation and excess length rejected');
