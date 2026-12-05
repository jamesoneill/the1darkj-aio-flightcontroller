#!/usr/bin/env python3
"""KiCad S-expression geometry pin audit (conservative, no native ERC substitute)."""
from pathlib import Path
from sexpr_audit import parse,children,one,pt
import math,json,sys,glob

def num(a):
 return float(a)
def pincoord(pin,inst):
 at=one(pin,'at');x,y,a=float(at[1]),float(at[2]),float(at[3]);cx,cy,rot=inst
 th=math.radians(rot);X=x*math.cos(th)-y*math.sin(th);Y=x*math.sin(th)+y*math.cos(th)
 return (round((cx+X)*10000),round((cy-Y)*10000))
def on(q,a,b):
 return ((q[0]-a[0])*(b[1]-a[1])==(q[1]-a[1])*(b[0]-a[0])) and min(a[0],b[0])<=q[0]<=max(a[0],b[0]) and min(a[1],b[1])<=q[1]<=max(a[1],b[1])
def audit(fn):
 d=parse(Path(fn).read_text());lib=one(d,'lib_symbols');refs={}
 for sym in children(lib,'symbol'):
  pins=[]
  for sub in children(sym,'symbol'):
   for p in children(sub,'pin'):
    nm=one(p,'name');pn=one(p,'number');pins.append((p, str(pn[1]) if pn else '?', str(nm[1]) if nm else '?'))
  refs[sym[1]]=pins
 wires=[tuple(pt(x) for x in children(one(w,'pts'),'xy')) for w in children(d,'wire')]
 lbl={pt(one(l,'at')):l[1] for t in ['global_label','label'] for l in children(d,t)}
 ncs={pt(one(x,'at')) for x in children(d,'no_connect')}
 c=0;un=[];wh=[];pm=[];mir=[]
 for inst in children(d,'symbol'):
  idn=one(inst,'lib_id'); at=one(inst,'at')
  if not idn or not at:continue
  k=idn[1];p=refs.get(k)
  if p is None:
   wh.append({'missing_lib_symbol':k});continue
  pos=(float(at[1]),float(at[2]),float(at[3]));cp={};
  ro=one(inst,'property');nm=ro[2] if ro else k
  m=one(inst,'mirror')
  if m:
   mir.append({'ref':nm,'mirror':m[1:]});continue
  for pin,pno,pnm in p:
   q=pincoord(pin,pos);c+=1
   touched=(q in lbl) or any(on(q,a,b) for a,b in wires) or q in ncs
   if not touched:
    un.append({'ref':nm,'pin':pno,'name':pnm,'point':q})
   elif q in ncs:
    pass
   else:
    cp[pno]=lbl.get(q,'wired')
  pm.append({'ref':nm,'lib_id':k,'pin_count':len(p),'wired_pins':len(cp)})
 return {'sheet':Path(fn).name,'pin_total':c,'unconnected_pin_count':len(un),
    'unconnected_sample':un[:40],'unknown_symbols':wh,'mirrored_skipped':mir,
    'components':len(pm),'body':pm[:2]}
if __name__=='__main__':
 r=[audit(f) for f in glob.glob(sys.argv[1])];print(json.dumps(r,indent=2))
