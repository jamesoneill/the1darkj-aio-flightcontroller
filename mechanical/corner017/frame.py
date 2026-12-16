"""Issue 17. Mechanical interference experiment only. No production exports."""
from pathlib import Path
import argparse, sys, math, hashlib, json
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'integrated'))
from sexpr_audit import parse, one, children
BOARD=ROOT/'hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb'
PROP=38.1
# Study variables, not motor or supplier specifications.
HUB=7.5
BEAM=1.7
THICK=1.8
POST=2.85
RING=1.6
GUARD_H=3
SPIDER=1.2

def check(ok,why):
    if not ok: raise ValueError(why)

def xy(x): return tuple(float(v) for v in x[1:3])

def orient(p):
    x,y=p
    return ((x-y)/math.sqrt(2),(x+y)/math.sqrt(2))

def marker(layer,form,tip,tail):
    # KiCad top view uses +Y down on both layers. Rotate the aircraft only once.
    dx,dy=orient((tip[0]-tail[0],tip[1]-tail[1]))
    check(math.hypot(dx,dy)>.01,'zero-length arrow')
    return dict(layer=layer,form=form,tip=orient(tip),tail=orient(tail),
                offset_deg=round(math.degrees(math.atan2(dx,-dy)),4))

def polygon_arrow(layer,points):
    """Recognise a symmetric seven-corner arrow regardless of start or winding."""
    check(len(points)==7 and len(set(points))==7,'arrow vertices')
    found=[]
    for i in range(7):
        tip,a,b,c,d,e,f=points[i:]+points[:i]
        tail=((c[0]+d[0])/2,(c[1]+d[1])/2)
        length=math.dist(tail,tip)
        if length<.01:continue
        u,v=(tip[0]-tail[0])/length,(tip[1]-tail[1])/length
        def proj(p):return ((p[0]-tail[0])*u+(p[1]-tail[1])*v,
                            (p[1]-tail[1])*u-(p[0]-tail[0])*v)
        (z,w),(s,t),(base,q),(base2,q2),(s2,t2),(z2,w2)=map(proj,[a,b,c,d,e,f])
        if (0<z<length and 0<abs(t)<abs(w) and t*w>0 and
            max(abs(k) for k in (z-s,z-s2,z-z2,w+w2,t-q,t+t2,q+q2,base,base2))<1e-5):
            found.append(marker(layer,'polygon',tip,tail))
    check(len(found)==1,'ambiguous or malformed arrow')
    return found[0]

def artwork(r,size,local):
    arrows=[]
    for layer in ['F.SilkS','B.SilkS']:
        polys=[p for p in children(r,'gr_poly') if one(p,'layer')[1]==layer]
        lines=[p for p in children(r,'gr_line') if one(p,'layer')[1]==layer]
        if size==40:
            check(len(polys)==1 and not lines,'expected one arrow per face')
            arrows.append(polygon_arrow(layer,[local(p) for p in children(one(polys[0],'pts'),'xy')]))
        elif layer=='F.SilkS':
            # 48 mm comparison uses three strokes sharing a tip.
            check(len(lines)==3 and not polys,'48 mm arrow strokes')
            parts=[{local(one(p,'start')),local(one(p,'end'))} for p in lines]
            shared=set.intersection(*parts)
            check(len(shared)==1 and all(len(p)==2 for p in parts),'48 mm tip')
            tip=shared.pop()
            a,b,tail=sorted([next(iter(p-{tip})) for p in parts],key=lambda p:math.dist(p,tip))
            m=((a[0]+b[0])/2,(a[1]+b[1])/2)
            check(math.dist(a,b)>0 and 0<math.dist(m,tip)<math.dist(tail,tip) and
                  abs(math.dist(a,tip)-math.dist(b,tip))<1e-5 and
                  abs(math.dist(m,tip)+math.dist(m,tail)-math.dist(tail,tip))<1e-5,
                  '48 mm arrow bisector')
            arrows.append(marker(layer,'strokes',tip,tail))
        else:
            check(not polys and not lines,'unexpected 48 mm rear artwork')
    check(len({a['offset_deg'] for a in arrows})==1,'opposing silk directions')
    return arrows

def optical_extent(fp):
    # These two footprint courtyards use only axis-aligned rectangles/lines.
    # Reserve the full declared stroke width around their vertices rather than
    # treating a line's centre as the occupied boundary. Native KiCad 10.0.8
    # containment is verified separately for the locked 40 mm return study.
    shapes=[v for v in fp[1:] if isinstance(v,list) and
            v and v[0].startswith('fp_') and one(v,'layer') and
            one(v,'layer')[1]=='B.CrtYd']
    check(shapes and all(v[0] in ('fp_rect','fp_line') for v in shapes),
          'unsupported optical courtyard geometry')
    bounds=[]
    for shape in shapes:
        stroke=float(one(one(shape,'stroke'),'width')[1])
        check(math.isfinite(stroke) and stroke>0,'explicit positive optical courtyard stroke required')
        for key in ('start','end'):
            point=xy(one(shape,key))
            check(all(math.isfinite(v) for v in point),'invalid optical courtyard coordinate')
            bounds.append(tuple(abs(v)+stroke for v in point))
    return tuple(max(p[axis] for p in bounds) for axis in (0,1))

def extract(path):
    data=path.read_bytes()
    r=parse(data.decode())
    def local(x):
        a,b=xy(x)
        return (round(a-120,6),round(b-120,6))
    sides=[]
    for e in r[1:]:
        if not isinstance(e,list) or not e[0].startswith('gr_') or one(e,'layer')[1]!='Edge.Cuts':continue
        check(e[0]=='gr_line','unexpected outline type')
        sides.append((local(one(e,'start')),local(one(e,'end'))))
    size=2*max(max(p) for p,q in sides)
    check(size in (40,48),'unexpected outline size')
    h=size/2
    vertices=[(-h,2-h),(2-h,-h),(h-2,-h),(h,2-h),(h,h-2),(h-2,h),(2-h,h),(-h,h-2)]
    check(sorted(sides)==sorted(zip(vertices,vertices[1:]+vertices[:1])),'outline endpoints or chamfer')
    check(sum(t[1]=='FRONT' for t in children(r,'gr_text'))==1,'front text missing or duplicated')
    arrows=artwork(r,size,local)
    mounts={}; optics={}; leads={}
    for fp in children(r,'footprint'):
        ref=next(p[2] for p in children(fp,'property') if p[1]=='Reference')
        p=local(one(fp,'at'))
        check(ref not in leads and ref not in mounts and ref not in optics,
              'duplicate mechanical reference '+ref)
        if ref in {f'TP{m}{i}0' for m in range(1,5) for i in range(3)}:
            check(len(children(fp,'pad'))==1 and xy(one(one(fp,'pad'),'at'))==(0,0),'phase pad centre')
            leads[ref]=orient(p)
        if ref in ('H1','H2','H3','H4'):
            pad=one(fp,'pad')
            check(pad[2:4]==['np_thru_hole','circle'] and float(one(pad,'drill')[1])==3 and
                  xy(one(pad,'at'))==(0,0),'mount hole geometry')
            mounts[ref]=orient(p)
        if ref in ('U503','U504'):
            check(one(fp,'layer')[1]=='B.Cu' and float((one(fp,'at')[3:]+[0])[0])%180==0,'optics orientation')
            w,d=optical_extent(fp)
            optics[ref]=[orient((p[0]+a*w,p[1]+b*d)) for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))]
    check(mounts=={ref:orient(pt) for ref,pt in zip(['H1','H2','H3','H4'],
        [(-12.75,-12.75),(-12.75,12.75),(12.75,-12.75),(12.75,12.75)])},'mount pattern')
    check(set(optics)=={'U503','U504'},'optics missing')
    check(len(leads)==12,'phase pads missing')
    return dict(phase_pads=leads,sha256=hashlib.sha256(data).hexdigest(),width=size,outline=list(map(orient,vertices)),
                mounts=mounts,optics=optics,optical_envelope='raw vertices plus full declared stroke width',
                arrows=arrows,front_offset_deg=arrows[0]['offset_deg'])

def distance(p,a,b):
    u,v=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((p[0]-a[0])*u+(p[1]-a[1])*v)/(u*u+v*v)))
    return math.dist(p,(a[0]+t*u,a[1]+t*v))

def trial(board,base=100,gap=1.25,wall=1.0):
    check(all(math.isfinite(v) and v>0 for v in (base,gap,wall)) and base>=65,'bad frame parameter')
    h=base/math.sqrt(8)
    r=PROP/2+gap+wall
    motors=[(a*h,b*h) for a,b in ((1,1),(1,-1),(-1,1),(-1,-1))]
    outline=board['outline']
    clear=min(distance(m,a,b) for m in motors for a,b in zip(outline,outline[1:]+outline[:1]))
    check(abs(clear-(base-board['width'])/2)<1e-7,'unexpected projection')
    arm_paths=[(mount,m) for mount in board['mounts'].values() for m in motors
               if sum(x*y for x,y in zip(mount,m))>0]
    pitch=math.hypot(*board['mounts']['H1'])
    inner=min(pitch-RING/2,pitch-POST,
              *(distance((0,0),a,b)-BEAM/2 for a,b in arm_paths),
              base/2-r, base/2-HUB)
    reserves={k:inner-max(math.hypot(*q) for q in v) for k,v in board['optics'].items()}
    leads={ref:math.dist(p,motors[int(ref[2])-1]) for ref,p in board['phase_pads'].items()}
    return dict(phase_pad_to_motor_axis=leads,motors=motors,beams=arm_paths,base=base,tip_gap=gap,wall=wall,outer=r,
                board_to_prop=clear-PROP/2,board_to_guard=clear-r,guard_to_guard=2*h-2*r,
                plan_width=2*(h+r),min_wheelbase_at_tangency=max(board['width']+2*r,2*math.sqrt(2)*r),
                central_clear_radius=inner,radial_budget_over_courtyards=reserves,
                optical_qualification=False,motor_fit=False,pack_fit=False,release=False)

def build(board,t):
    import cadquery as cq
    check(min(t['board_to_guard'],t['guard_to_guard'],*t['radial_budget_over_courtyards'].values())>0,'plan clash')
    def disk(p,r,z=0,height=THICK,inner=None):
        w=cq.Workplane('XY',origin=(p[0],-p[1],z)).circle(r)
        if inner:w=w.circle(inner)
        return w.extrude(height).val()
    def segment(p,q,width):
        length=math.dist(p,q)
        a=math.degrees(math.atan2(p[1]-q[1],q[0]-p[0]))
        shape=cq.Workplane('XY').box(length,width,THICK,centered=(True,True,False)).val()
        return shape.rotate((0,0,0),(0,0,1),a).translate(((p[0]+q[0])/2,-(p[1]+q[1])/2,0))
    pitch=math.hypot(*board['mounts']['H1'])
    core=disk((0,0),pitch+RING/2,inner=pitch-RING/2)
    parts=[segment(p,q,BEAM) for p,q in t['beams']]
    cuts=[]
    for p in board['mounts'].values():
        parts.append(disk(p,POST,height=5))
        cuts.append(disk(p,1.5,-1,7))
    r=t['outer']
    for p in t['motors']:
        parts.append(disk(p,HUB)) # solid allocation only, motor pattern unknown
        parts.append(disk(p,r,8,GUARD_H,r-t['wall']))
        for i in range(3):
            a=math.atan2(p[1],p[0])+i*math.tau/3
            q=(p[0]+(r-t['wall']/2)*math.cos(a),p[1]+(r-t['wall']/2)*math.sin(a))
            parts.extend([segment(p,q,SPIDER),disk(q,t['wall']/2,height=9)])
    body=core.fuse(*parts).cut(*cuts).clean()
    check(body.isValid() and len(body.Solids())==1,'frame must be one valid study solid')
    aperture=disk((0,0),t['central_clear_radius']-.001,-1,13)
    check(body.intersect(aperture).Volume()<1e-5,'obstructed aperture')
    for p in t['motors']:
        check(body.intersect(disk(p,PROP/2,8,GUARD_H)).Volume()<1e-5,'guard plane intrusion')
    return dict(cadquery=cq.__version__,nominal_frame_volume_mm3=round(body.Volume(),4),
                solid_count=len(body.Solids()),interference_checks=5)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--board',type=Path,default=BOARD)
    a.add_argument('--other',type=Path)
    a.add_argument('--base',type=float,default=100)
    a.add_argument('--gap',type=float,default=1.25)
    a.add_argument('--wall',type=float,default=1)
    a.add_argument('--cad',action='store_true')
    a.add_argument('--out',type=Path,required=True)
    args=a.parse_args()
    studies=[]
    for path in [args.board]+([args.other] if args.other else []):
        board=extract(path); model=trial(board,args.base,args.gap,args.wall)
        result=dict(board=board,model=model)
        if args.cad: result['solid']=build(board,model)
        studies.append(result)
    args.out.mkdir(exist_ok=True,parents=True)
    (args.out/'geometry.json').write_text(json.dumps(studies,indent=2)+'\n')
    template=Path(__file__).with_name('viewer.html').read_text()
    (args.out/'Nuron-Frame-Study.html').write_text(template.replace('/*DATA*/',json.dumps(studies)))
    for s in studies:
        print(s['board']['width'],s.get('solid'),{k:v for k,v in s['model'].items() if k not in ('motors','beams')})
if __name__=='__main__':main()
