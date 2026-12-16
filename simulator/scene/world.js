// SPDX-License-Identifier: MIT
// Adapted from the original the1darkj WHOOP AIO procedural street exercise.
function makeStreet(){
  const g=new Mesh();
  const fixed=[...drawBuildings(g),...drawStreet(g)];
  // Launch pad and exercise turnaround markers. Paint only.
  for(const z of [0,3,5.2]) {
    g.cyl(0,.017,z,.48,.01,'#ffcc55',36);
    g.cyl(0,.024,z,.415,.01,'#354153',36);
    g.box(0,.033,z,.39,.01,.075,'#fffced');
    for(const x of [-.16,.16])g.box(x,.033,z,.06,.01,.43,'#fffced');
  }
  function actors(t,mode,mesh=null){
    return mode==='quiet'?[]:drawActors(mesh,t+(mode==='rush'?6:0));
  }
  return {g,fixed,actors,at:(t,mode)=>fixed.concat(actors(t,mode))};
}
