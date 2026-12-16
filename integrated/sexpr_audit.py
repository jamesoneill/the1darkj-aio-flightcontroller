#!/usr/bin/env python3
"""Conservative KiCad schematic geometry audit; DOES NOT REPLACE KiCad ERC.
Finds same-sheet copper components (wire endpoints, segments, junctions, labels)
and detects global labels with differing names shorted on one component.
"""
import re,math,json,sys,glob
from collections import defaultdict,Counter
from pathlib import Path
T=re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^()\s]+')
def parse(s):
    tokens=T.findall(s);stack=[];root=None
    for t in tokens:
        if t=='(':
            a=[]
            if stack: stack[-1].append(a)
            stack.append(a)
        elif t==')':
            if not stack: raise ValueError('Extra close')
            root=stack.pop()
        else:
            if not stack: raise ValueError('Atom outside')
            if t.startswith('"'):
                try: t=json.loads(t)
                except ValueError: t=t[1:-1]
            stack[-1].append(t)
    if stack: raise ValueError('Extra open')
    return root
def children(node,key):return [x for x in node[1:] if isinstance(x,list) and x and x[0]==key]
def one(node,key):
    a=children(node,key);return a[0] if a else None
def pt(s): return (round(float(s[1])*10000),round(float(s[2])*10000))
def center(s):return (float(s[1]),float(s[2]),float(s[3]) if len(s)>3 else 0)
class UF:
    def __init__(self):self.p={}
    def find(self,x):
        if x not in self.p:self.p[x]=x
        if self.p[x]!=x:self.p[x]=self.find(self.p[x])
        return self.p[x]
    def u(self,a,b):
        ra,rb=self.find(a),self.find(b)
        if ra!=rb:self.p[rb]=ra

def audit(fn):
    d=parse(Path(fn).read_text()); uf=UF(); edges=[];labs=[];junc=[];wireend=[]
    for e in children(d,'wire'):
        pts=children(one(e,'pts'),'xy')
        if len(pts)!=2: continue
        a,b=pt(pts[0]),pt(pts[1]);edges.append((a,b));wireend.extend([a,b]);uf.u(a,b)
    for e in children(d,'junction'):
        p=one(e,'at');junc.append(pt(p))
    for typ in ['global_label','label','hierarchical_label']:
        for e in children(d,typ):
            p=one(e,'at');labs.append((pt(p),e[1],typ))
    # labels and wire endpoints on segment interior join it (not crossing wires without a junction)
    def on_segment(q,a,b):
        cross=(q[0]-a[0])*(b[1]-a[1])-(q[1]-a[1])*(b[0]-a[0])
        return cross==0 and min(a[0],b[0])<=q[0]<=max(a[0],b[0]) and min(a[1],b[1])<=q[1]<=max(a[1],b[1])
    for p in set(wireend+junc+[x[0] for x in labs]):
        for a,b in edges:
            if on_segment(p,a,b):uf.u(p,a)
    # A no-connect marker on an actual wire is contradictory, even if the
    # legacy pin-contact checker otherwise counts the pin as touched.
    ncs=[pt(one(e,'at')) for e in children(d,'no_connect')]
    conflicts_nc=sorted(set(q for q in ncs if any(on_segment(q,a,b) for a,b in edges) or any(q==p for p,_,_ in labs)))
    members=defaultdict(list)
    for p,n,t in labs:members[uf.find(p)].append(n)
    collisions={str(k):sorted(set(v)) for k,v in members.items() if len(set(v))>1}
    # same-name labels are global; no same-sheet label shorts expected
    dangling=[]
    for p,name,kind in labs:
        if not any(on_segment(p,a,b) for a,b in edges): dangling.append({'label':name,'point':p,'type':kind})
    return {'file':Path(fn).name,'wires':len(edges),'labels':len(labs),'junctions':len(junc),
      'distinct_label_names':len(set(n for p,n,t in labs)), 'copper_short_conflicts':collisions,
      'labels_not_on_wires':len(dangling),'dangling_label_sample':dangling[:30],
      'no_connect_markers':len(ncs), 'no_connect_conflicts':conflicts_nc,
      'parser':'geom-wire-v2 (not ERC)'}
if __name__=='__main__':
  r=[audit(f) for f in glob.glob(sys.argv[1])]
  print(json.dumps(r,indent=2))
