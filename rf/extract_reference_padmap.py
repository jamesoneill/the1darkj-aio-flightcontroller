#!/usr/bin/env python3
"""Verify and reproduce the pad map from the exact pinned AnyLeaf CAD blobs.
Usage: python3 rf/extract_reference_padmap.py PATH_TO_ANYLEAF_CHECKOUT
Does not require internet when the checkout is already present.
"""
import hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R/'integrated'))
from sexpr_audit import parse,children,one
EXPECTED={'single radio schematic.kicad_sch':'a5c02bddc7e9a1fb210c54d3561e1e0381a5f432','single radio pcb.kicad_pcb':'a69d6115d202f14f8c05e5c32c55f0d2c77999c6'}
def load(root,name):
    b=(root/'kicad files'/name).read_bytes();sha=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
    if sha!=EXPECTED[name]:raise ValueError(f'Upstream blob hash mismatch: {name}: {sha}')
    return parse(b.decode())
def prop(x,k):return next(p[2] for p in children(x,'property') if p[1]==k)
def extract(root):
    s=load(root,'single radio schematic.kicad_sch');b=load(root,'single radio pcb.kicad_pcb')
    lib={x[1]:x for x in children(one(s,'lib_symbols'),'symbol')}
    fps={next(t[2] for t in children(x,'fp_text') if t[1]=='reference'):x for x in children(b,'footprint')}
    rows=[]
    for x in children(s,'symbol'):
        ref=prop(x,'Reference')
        if ref.startswith('#'):continue
        names={one(p,'number')[1]:one(p,'name')[1] for z in children(lib[one(x,'lib_id')[1]],'symbol') for p in children(z,'pin')}
        pads={}
        for p in children(fps[ref],'pad'):
            if not p[1]:continue
            n=one(p,'net');net=n[2] if n else '-'
            if p[1] in pads and pads[p[1]]!=net:raise ValueError(f'Duplicate pad disagreement: {ref}:{p[1]}')
            pads[p[1]]=net
        rows.append('\t'.join([ref,prop(x,'Value'),prop(x,'Footprint'),'|'.join(f'{n}:{names.get(n,"?")}:{net}' for n,net in pads.items())]))
    return sorted(rows)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit(__doc__)
    rows=extract(Path(sys.argv[1]));expected=sorted(l for l in (R/'rf/anyleaf-single-radio-padmap.tsv').read_text().splitlines() if l and not l.startswith('#'))
    if rows!=expected:raise SystemExit('BLOCK: pinned CAD pad map differs from snapshot')
    print(f'PASS: exact Git blob IDs and {len(rows)} source component rows matched')
