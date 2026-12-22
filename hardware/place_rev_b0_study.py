#!/usr/bin/env python3
"""Partial, net-bearing CAD placement study, NOT the release PCB.
Only use bundled footprint geometry and uniquely resolved schematic pin labels.
Never invent missing geometry, copper routes, electrical tests or native DRC.
"""
import csv, json, math, re, sys, uuid
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
R=Path(__file__).resolve().parents[1]; O=R/'hardware/rev-b0'; I=R/'integrated'; sys.path.insert(0,str(I))
from sexpr_audit import parse,children,one,pt,UF
from pin_connect_audit import pincoord,on
Q=lambda x:json.dumps(str(x),ensure_ascii=False)
U=lambda x:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/placement-study/'+x))
TOK=re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^()\s]+')
def blocks(s):
 depth=0; begin=None
 for t in TOK.finditer(s):
  if t.group()=='(':
   depth+=1
   if depth==2:begin=t.start()
  elif t.group()==')':
   if depth==2:yield s[begin:t.end()]
   depth-=1
 assert depth==0

def props(x):return {p[1]:p[2] for p in children(x,'property')}
with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as inventory_file:
 rows={r['reference']:r for r in csv.DictReader(inventory_file)}
# Fixed placement anchors; actual footprint geometry, not assumed body boxes.
# Motor and RF sections deliberately left free for native routing.
loc={'U1301':(113.25,118,'F'),'U101':(126.75,118,'F'),'U102':(121.0,115,'F'),
     'Y101':(125.0,123.8,'F'),'U503':(120,125.2,'B'),'U504':(120,131.3,'B'),
     'U301':(123,107.8,'F'),'U303':(114.7,107.8,'F'), 'U320':(119.5,121.8,'F'),
     'J601':(120,136.5,'F'),'C601':(120,130.5,'F')}
# Reserve a local bottom-side SMPS cluster before packing other passives.
# With the existing mirrored geometry, pad 1 is to the right of L1501 and
# faces U1501 SW on its left. Keep the top-side BGA bypass cluster untouched.
# Bottom clearance, native orientation, vias and EMI still require review.
loc.update({'L1501':(109,116,'B'),'U1501':(113,116,'B'),
            'C1501':(113.25,114,'B'),'C1502':(104.75,116,'B'),
            'C1503':(104.75,118,'B'),'R1501':(113,118,'B'),
            'R1502':(109,119.5,'B'),'TP1501':(106.5,119.5,'B')})
# Preserve the original mechanical motor numbering: M4 left front, M2 right front, M3 left rear, M1 right rear.
for motor,x,start_y in ((4,102.5,112),(2,137.5,112),(3,102.5,122),(1,137.5,122)):
 for phase in range(3):loc[f'TP{motor*100+phase*10}']=(x,start_y+phase*2.5,'F')
# Place AI local capacitors near the processor as an initial, unrouted placement.
# Their final location must follow each pin group, power loop and BGA escape analysis.
for i in range(1301,1334):
 r='C'+str(i)
 if r in rows:
  k=i-1301;loc[r]=(108.5+(k%7)*1.5,124.5+(k//7)*1.9,'F')
# Initial historical packing envelope. The final courtyard repair/audit below also
# includes circular courtyards; these legacy envelopes preserve unrelated placements.
@lru_cache(maxsize=None)
def bbox(ref):
 d=parse((R/rows[ref]['footprint_path']).read_text()); pts=[]
 for kind in ('fp_line','fp_rect'):
  for e in children(d,kind):
   if one(e,'layer')[1]!='F.CrtYd':continue
   for tag in ('start','end'):
    v=one(e,tag);pts.append(tuple(map(float,v[1:3])))
 if not pts:
  for pad in children(d,'pad'):
   a=one(pad,'at');z=one(pad,'size');x,y=map(float,a[1:3]);w,h=map(float,z[1:3]);pts.extend([(x-w/2,y-h/2),(x+w/2,y+h/2)])
 assert pts,ref
 return min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts)
def rect(ref,x,y,side):
 a,b,c,d=bbox(ref)
 if side=='B':a,c=-c,-a
 return x+a,y+b,x+c,y+d
# Conservative 3 mm square half-width keepout around mechanical mounting holes.
mounts=[(x-3,y-3,x+3,y+3) for x in (107.25,132.75) for y in (107.25,132.75)]
def disjoint(a,b,gap=.15):return a[2]+gap<=b[0] or b[2]+gap<=a[0] or a[3]+gap<=b[1] or b[3]+gap<=a[1]
def inside(a):
 return a[0]>=101 and a[1]>=101 and a[2]<=139 and a[3]<=139 and a[0]+a[1]>=202.5 and a[2]+a[3]<=277.5 and a[2]-a[1]<=37.5 and a[3]-a[0]<=37.5
occupied={'F':list(mounts),'B':list(mounts)}
for ref,(x,y,side) in loc.items():
 if ref.startswith('C13'):continue
 a=rect(ref,x,y,side);assert inside(a) and all(disjoint(a,b) for b in occupied[side]),('fixed anchor conflict',ref,a,[b for b in occupied[side] if not disjoint(a,b)]);occupied[side].append(a)
# Pack the known AI capacitor courtyards around the BGA, largest first. This is a fit study, not power-integrity placement.
caprefs=[r for r in loc if r.startswith('C13')]
caprefs.sort(key=lambda r: -((bbox(r)[2]-bbox(r)[0])*(bbox(r)[3]-bbox(r)[1])))
candidates=sorted(((x/4,y/4) for x in range(410,489) for y in range(446,523)),key=lambda p:(p[0]-113.25)**2+(p[1]-118)**2)
for ref in caprefs:
 for x,y in candidates:
  a=rect(ref,x,y,'F')
  if inside(a) and all(disjoint(a,b) for b in occupied['F']):
   occupied['F'].append(a);loc[ref]=(x,y,'F');break
 else:raise ValueError('No conservative study position for '+ref)
# Add only the 021 recovered AI input-chain components with bundled land geometry.
# Group each circuit around the AI region; this is courtyard packing, not qualified power-loop placement.
# Keep switch/inductor/input/output capacitor candidates close by using each IC as anchor.
# Distances are placement screens only; loop inductance and layer allocation remain unknown.
clusters=[(('U1601','L1601','C1601','C1602','C1603','R1601','R1602','R1603','R1604','TP1601'),(126,126)),
          (('U2201','C2201','R2201','R2202','U2001','C2001','C2002','C2003'),(121,105)),
          (('U2101','C2102','R2101','R2102','C2101','R2103'),(128,110)),
          (('U1701','C1701','C1702','R1701'),(109,113))]
for refs,anchor in clusters:
 for ref in refs:
  assert rows[ref]['footprint_path'], ref
  if ref=='U2001': anchor=loc['U2201'][:2]
  if ref in ('C2001','C2002','C2003'): anchor=loc['U2001'][:2]
  candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
  for x,y in candidates:
   a=rect(ref,x,y,'F')
   if inside(a) and all(disjoint(a,b) for b in occupied['F']):
    occupied['F'].append(a);loc[ref]=(x,y,'F');break
  else:raise ValueError('No conservative study position for '+ref)
  if ref in ('U1601','U2201','U2101','U1701','U1501'): anchor=loc[ref][:2]
# 026: bottom-side auxiliary buck cluster. The original U320 top anchor
# was reserved during earlier packing to preserve every unrelated coordinate.
# Move only this regulator; align mirrored L320 pad 1 towards mirrored SW.
loc['U320']=(120,116,'B')
for ref,(x,y) in [('U320',(120,116)),('L320',(116.75,116.25)),('C320',(119,113.25))]:
 a=rect(ref,x,y,'B');assert inside(a) and all(disjoint(a,b) for b in occupied['B']),('aux fixed conflict',ref,a,[b for b in occupied['B'] if not disjoint(a,b)])
 occupied['B'].append(a);loc[ref]=(x,y,'B')
for ref in ('C321','C322','R320','R321','C323','R322','R323'):
 anchor=loc['U320'][:2] if ref not in ('C321','C322') else loc['L320'][:2]
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
# 027: add auxiliary 3.3V switch on underside; preserve earlier coordinates.
anchor=(114,108)
for ref in ('U2301','C2301','C2302','R2301'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
 if ref=='U2301':anchor=loc[ref][:2]
# 028: recovered discharge observation and main-rail validity cluster; no control connections.
for refs, anchor in [(('U1801','R1801','R1802','R1803','R1804','C1801'), (113,118)), (('U1901','R1901','C1901'), (126,126))]:
 for ref in refs:
  candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
  for x,y in candidates:
   a=rect(ref,x,y,'B')
   if inside(a) and all(disjoint(a,b) for b in occupied['B']):
    occupied['B'].append(a);loc[ref]=(x,y,'B');break
  else:raise ValueError('No conservative study position for '+ref)
  if ref.startswith('U'):anchor=loc[ref][:2]
# 029: add reservoir validity supervisor, preserving all previous locations.
anchor=loc['U2101'][:2]
for ref in ('U1902','R1902','C1902'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
 if ref=='U1902':anchor=loc[ref][:2]
# 030: upstream startup permission; bottom-side draft near charger.
anchor=loc['U2201'][:2]
for ref in ('U2401','C2402','R2401','R2402','C2401','R2403','R2404'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
 if ref=='U2401':anchor=loc[ref][:2]
# 031: restart latch and request gating; keep all previous placements.
anchor=loc['U2401'][:2]
for ref in ('U2402','C2403','U2403','C2404'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
 if ref.startswith('U'):anchor=loc[ref][:2]
# 032: auxiliary parent-rail observation, keep 031 coordinates intact.
anchor=loc['U1801'][:2]
for ref in ('U2501','R2501','R2502','R2503','R2504','C2501'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
 if ref=='U2501':anchor=loc[ref][:2]
# 033: independent control reservoir, preserve previous coordinates.
anchor=loc['U2501'][:2]
for ref in ('U2601','R2601','R2602','C2601','C2602','C2603'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
 if ref=='U2601':anchor=loc[ref][:2]
# 034: control validity supervisor near auxiliary comparator.
anchor=loc['U2501'][:2]
for ref in ('U2701','C2701','R2701'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
 if ref=='U2701':anchor=loc[ref][:2]
# 035: switched discharge near corresponding regulator. Bottom-side mechanical study only.
for refs,anchor in [(('Q2801','R2801','R2803'),loc['U320'][:2]),(('Q2802','R2802','R2804'),loc['U2301'][:2])]:
 for ref in refs:
  candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
  for x,y in candidates:
   a=rect(ref,x,y,'B')
   if inside(a) and all(disjoint(a,b) for b in occupied['B']):
    occupied['B'].append(a);loc[ref]=(x,y,'B');break
  else:raise ValueError('No conservative study position for '+ref)
  if ref.startswith('Q'):anchor=loc[ref][:2]
# 036: logic veto near separate control supply and the existing discharge gates.
for refs,anchor in [(('U2901','C2901','R2901'),loc['U2701'][:2]),(('U2902','C2902'),loc['Q2801'][:2]),(('U2903','C2903'),loc['Q2802'][:2])]:
 for ref in refs:
  candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
  for x,y in candidates:
   a=rect(ref,x,y,'B')
   if inside(a) and all(disjoint(a,b) for b in occupied['B']):
    occupied['B'].append(a);loc[ref]=(x,y,'B');break
  else:raise ValueError('No conservative study position for '+ref)
  if ref.startswith('U'):anchor=loc[ref][:2]
# 037 candidate bulk retention bank: preserve previous coordinates.
anchor=loc['U2001'][:2]
for ref in ('C3001','C3002'):
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-anchor[0])**2+(p[1]-anchor[1])**2,p))
 for x,y in candidates:
  a=rect(ref,x,y,'B')
  if inside(a) and all(disjoint(a,b) for b in occupied['B']):
   occupied['B'].append(a);loc[ref]=(x,y,'B');break
 else:raise ValueError('No conservative study position for '+ref)
# Issue #6: the imported testpoint land uses fp_circle for its 2 mm courtyard.
# Earlier packing fell back to the 1 mm copper pad and silently overlapped it.
# Repair only these two testpoints after packing so other reviewed coordinates do
# not move. This remains an unrouted placement study, not native DRC approval.
@lru_cache(maxsize=None)
def courtyard_bbox(ref):
 a,b,c,d=bbox(ref)
 footprint=parse((R/rows[ref]['footprint_path']).read_text())
 for tag in ('fp_arc','fp_poly'):
  if any(one(shape,'layer')[1]=='F.CrtYd' for shape in children(footprint,tag)):
   raise ValueError('Unsupported courtyard geometry for '+ref+': '+tag)
 for circle in children(footprint,'fp_circle'):
  if one(circle,'layer')[1]!='F.CrtYd':continue
  center=tuple(map(float,one(circle,'center')[1:3]))
  end=tuple(map(float,one(circle,'end')[1:3]))
  radius=math.dist(center,end)
  # Include the courtyard stroke, conservatively, in this static screen.
  stroke=one(circle,'stroke');width=float(one(stroke,'width')[1]) if stroke else 0
  radius+=width/2
  a,b,c,d=min(a,center[0]-radius),min(b,center[1]-radius),max(c,center[0]+radius),max(d,center[1]+radius)
 return a,b,c,d

def courtyard_rect(ref,x,y,side):
 a,b,c,d=courtyard_bbox(ref)
 if side=='B':a,c=-c,-a
 return x+a,y+b,x+c,y+d

relocations={}
for ref in ('TP1501','TP1601'):
 old_x,old_y,side=loc[ref]
 obstacles=list(mounts)+[courtyard_rect(other,*position) for other,position in loc.items() if other!=ref and position[2]==side]
 candidates=sorted(((x/4,y/4) for x in range(404,553) for y in range(404,553)),key=lambda p:((p[0]-old_x)**2+(p[1]-old_y)**2,p))
 for x,y in candidates:
  candidate=courtyard_rect(ref,x,y,side)
  if inside(candidate) and all(disjoint(candidate,other) for other in obstacles):
   loc[ref]=(x,y,side)
   relocations[ref]={'from_mm':[old_x,old_y],'to_mm':[x,y],'side':side,'reason':'issue #6: include circular testpoint courtyard instead of copper-pad bounds'}
   break
 else:raise ValueError('No circular courtyard repair position for '+ref)
# Audit every final envelope, including every circular courtyard, after repair.
# A future curved courtyard cannot silently fall back to copper-pad bounds.
for ref,position in loc.items():
 a=courtyard_rect(ref,*position)
 assert inside(a) and all(disjoint(a,hole) for hole in mounts),ref
 assert all(disjoint(a,courtyard_rect(other,*other_position)) for other,other_position in loc.items() if other!=ref and other_position[2]==position[2]),ref

# The full circuit inventory remains authoritative; no other parts are silently deemed placed.
def sheet_info(name):
 d=parse((O/'sheets'/name).read_text()); lib={s[1]:s for s in children(one(d,'lib_symbols'),'symbol')}; uf=UF()
 edges=[tuple(pt(x) for x in children(one(w,'pts'),'xy')) for w in children(d,'wire')]; labels=[]
 for a,b in edges:uf.u(a,b)
 for typ in ('global_label','label','hierarchical_label'):
  for l in children(d,typ):
   q=pt(one(l,'at'));n=l[1] if typ=='global_label' else '/'+name[:-10]+'/'+l[1];labels.append((q,n))
 for q in {q for q,n in labels}|{pt(one(j,'at')) for j in children(d,'junction')}|{q for e in edges for q in e}:
  for a,b in edges:
   if on(q,a,b):uf.u(q,a)
 names=defaultdict(set)
 for q,n in labels:names[uf.find(q)].add(n)
 ncs={pt(one(x,'at')) for x in children(d,'no_connect')}
 out={}
 for s in children(d,'symbol'):
  p=props(s); ref=p['Reference']; coords=tuple(map(float,one(s,'at')[1:])); unit=int(one(s,'unit')[1]); sd=lib[one(s,'lib_id')[1]]; ns={}; errors=[]
  if one(s,'mirror'):continue
  for sub in children(sd,'symbol'):
   # KiCad common (0) and current-unit pin definitions only.
   try: u=int(sub[1].rsplit('_',2)[1])
   except (ValueError,IndexError):continue
   if u not in (0,unit):continue
   for pin in children(sub,'pin'):
    pn=one(pin,'number')[1];q=pincoord(pin,coords)
    if q in ncs:ns[pn]=None;continue
    for a,b in edges:
     if on(q,a,b):uf.u(q,a)
    matches=names.get(uf.find(q),set())
    if len(matches)==1:ns[pn]=next(iter(matches))
    else:errors.append({'pin':pn,'labels':sorted(matches)})
  inst=one(s,'instances'); proj=one(inst,'project'); path=one(proj,'path')[1]+'/'+one(s,'uuid')[1]
  out[ref]=(ns,errors,path)
 return out
infos={s:sheet_info(s) for s in {rows[r]['sheet'] for r in loc}}
selected=[];skipped=[]
for ref,(x,y,side) in loc.items():
 r=rows[ref]; path=r['footprint_path']; maps=infos[r['sheet']].get(ref)
 if not path or not maps:skipped.append([ref,'no bundled geometry or mapped symbol']);continue
 raw=(R/path).read_text(); d=parse(raw); pads={p[1] for p in children(d,'pad') if p[1]}; ns,errors,instance=maps
 if errors or set(ns)!=pads:skipped.append([ref,'pin mapping incomplete or pad set differs',errors,sorted(set(ns)^pads)]);continue
 selected.append((ref,r,x,y,side,raw,ns,instance))
active_nets = {n for *_, ns, instance in selected for n in ns.values() if n}
# Keep previous board net numbers stable when retiring the unpowered IMU island.
ordered_nets = sorted(active_nets | {'+3V3_IMU'})
netids = {name: i for i, name in enumerate(ordered_nets, start=1) if name in active_nets}
# Use original board outline and mounting holes. The board name and silk deliberately say DRAFT.
base=(R/'mechanical/the1darkj-rev-a8-40mm-frame.kicad_pcb').read_text();base=base.rstrip()[:-1]
base=base.replace('(47 "Dwgs.User" user) (48 "Cmts.User" user)','(40 "Dwgs.User" user) (41 "Cmts.User" user) (46 "B.CrtYd" user) (47 "F.CrtYd" user) (48 "B.Fab" user) (49 "F.Fab" user)')
base=base.replace('40mm mechanical only','40mm partial placement study').replace('A8 / FRAME','B0 / DRAFT').replace('NO ELECTRICAL NETS OR ROUTED COPPER; NOT FOR FABRICATION','PARTIAL PLACEMENT / NO ROUTED COPPER / NOT FOR FABRICATION').replace('WHOOP AIO / A8','WHOOP AIO / B0 DRAFT').replace('(at 120 116 0)','(at 120 102 0)').replace('(at 120 120 0)','(at 120 138.7 0)')
# Keep mechanical drawing guides, but relocate prototype labelling off copper where it overlaps a study part.
base=re.sub(r'(\(gr_text "(?:BAT -   \+|SN P1-____)"[^\n]*?)\(layer "F.SilkS"\)',r'\1(layer "Dwgs.User")',base)
base=base.replace('(net 0 "")','(net 0 "")\n'+'\n'.join(f'(net {n} {Q(k)})' for k,n in netids.items()))
def flip(b):
 b=re.sub(r'"F\.(Cu|Paste|Mask|SilkS|Fab|CrtYd|Adhes)"',r'"B.\1"',b)
 # Mirror local X coordinates, including polygon, pad, arc, and text anchor positions.
 def coord(m):
  tag,x,y,a=m.groups();return '('+tag+' '+str(-float(x))+' '+y+(' '+str(-float(a)) if a is not None else '')+')'
 b=re.sub(r'\((at|start|end|center|mid|xy)\s+(-?[\d.]+)\s+(-?[\d.]+)(?:\s+(-?[\d.]+))?\)',coord,b)
 return b
embedded=[];summary=[]
def embedded_part(ref, r, x, y, side, raw, ns, instance, angle=0):
 if angle not in (0,90,-90,180) or (angle and side!='F'):
  raise ValueError('Unsupported placement transform')
 parts=[]
 for b in blocks(raw):
  d=parse(b); tag=d[0]
  if tag in ('version','generator','generator_version','layer','at','tstamp','uuid','path','model'):continue
  if tag=='property' and d[1] in ('Reference','Value'):
   value=ref if d[1]=='Reference' else r['value'];b=re.sub(r'^(\(property\s+"[^"]+"\s+)"(?:\\.|[^"\\])*"',lambda m:m[1]+Q(value),b,count=1)
  if tag=='fp_text' and d[1] in ('reference','value'):
   # Legacy library text must become an actual board instance reference/value.
   label='Reference' if d[1]=='reference' else 'Value'; value=ref if label=='Reference' else r['value']
   b=re.sub(r'^\(fp_text\s+(?:reference|value)\s+"(?:\\.|[^"\\])*"',lambda m:'(property '+Q(label)+' '+Q(value),b,count=1)
  # The larger DBV sits under C1701's old top legend. Keep its
  # reference on the assembly layer, clear of U1701 EN and NC lands.
  if ref=='C1701' and b.startswith('(property "Reference"'):
   b=b.replace('"F.SilkS"','"F.Fab"')
  if tag=='pad':
   if angle:
    at=one(d,'at')
    rotation=angle+(float(at[3]) if len(at)>3 else 0)
    b,nsub=re.subn(r'\(at\s+[^)]+\)',f'(at {at[1]} {at[2]} {rotation:g})',b,count=1)
    if nsub!=1:raise ValueError('Missing local pad position')
   assert not one(d,'net')
   net=ns.get(d[1]);
   if net:b=b[:-1]+f' (net {netids[net]} {Q(net)}))'
  # Unique UUIDs in each embedded copy, retaining exact geometry.
  b=re.sub(r'\((?:uuid|tstamp)\s+[^)]+\)',lambda m:'(uuid '+U(ref+'/'+m[0])+')',b)
  if side=='B':
   b=flip(b)
  parts.append(b)
 orientation=' '+str(angle) if angle else ''
 line=f'(footprint {Q(r["footprint"])} (layer "{side}.Cu") (at {x} {y}{orientation}) (uuid {U(ref)}) (path {Q(instance)})\n'+'\n'.join(parts)+'\n)'
 entry={'reference':ref,'value':r['value'],'side':side,'x_mm':x,'y_mm':y,'pin_count':len(ns),'connected_named_pads':sum(v is not None for v in ns.values()),'source_footprint':r['footprint_path']}
 if angle:entry['angle_deg']=angle
 return line,entry

for args in selected:
 line,entry=embedded_part(*args)
 embedded.append(line)
 summary.append(entry)
board=base+'\n'+'\n'.join(embedded)+'\n(gr_text "PARTIAL / UNROUTED - NOT FOR FAB" (at 120 135 0) (layer "Dwgs.User") (effects (font (size 0.7 0.7) (thickness 0.1))))\n)\n'
board_path=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';board_path.write_text(board)
d=parse(board);assert len(children(d,'footprint'))==4+len(selected);assert len(children(d,'segment'))==0
report={'status':'PARTIAL / UNROUTED / NOT FOR FABRICATION','placed_electrical_footprints':len(selected),'named_nets':len(netids),'tracks':0,'vias':0,'all_on_board_symbols':sum(r['on_board']=='1' for r in rows.values()),'placed':summary,'skipped':skipped,'native_eda_validation':'NOT RUN','static_rectangular_fit':'PASS for all selected line/rectangle/circle courtyard or pad envelopes after repair; 0.15 mm gap; mounting square keepouts; not DRC','reviewed_relocations':relocations,'note':'Coordinates are an initial mechanical study; no courtyard, optical clearance, BGA escape, electrical rule, DRC or manufacturing approval.'}
(R/'validation/b0-placement-study.json').write_text(json.dumps(report,indent=2)+'\n');print('Partial study:',len(selected),'footprints;',len(netids),'named nets;',len(skipped),'rejected placements;',0,'tracks')
