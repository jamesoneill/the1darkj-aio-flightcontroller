"""KiCad 10 geometric and electrical audit of the two off-pad BGA exits.

Run with /usr/bin/python3 -B audit_escape.py PRE_ROUTE.kicad_pcb HDI.kicad_pcb.
All operations are read-only. The independent thresholds below screen this
specific layout. They convey no supplier, stencil, stack-up or SI approval.
"""
import argparse
from collections import Counter
from math import hypot
from pathlib import Path
import pcbnew as k

F, I = k.F_Cu, k.In1_Cu
PCLK, ENABLE = 'CAM_PCLK', 'CAM_CLK_DISABLE'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def nm(x):
    return round(x * 1e6)


def track(net, x, y, a, b, width, layer=F):
    return (net, layer, nm(width), *sorted(((nm(x), nm(y)), (nm(a), nm(b)))))


def signature(t):
    return (t.GetNetname(), t.GetLayer(), t.GetWidth(),
            *sorted((tuple(t.GetStart()), tuple(t.GetEnd()))))


DELTAS = Counter([
    track(PCLK, 115.75, 121.00, 115.25, 120.50, .12),
    track(PCLK, 115.25, 120.50, 117.28, 122.53, .20, I),
    track(PCLK, 117.28, 122.53, 119.48, 122.53, .20, I),
    track(PCLK, 119.48, 122.53, 119.63, 122.38, .20),
    track(PCLK, 119.63, 122.38, 120.265, 122.38, .20),
    track(ENABLE, 110.75, 119.00, 110.75, 119.75, .20),
    track(ENABLE, 110.75, 119.75, 111.75, 119.75, .20, I),
    track(ENABLE, 111.75, 119.75, 116.51, 114.99, .20, I),
    track(ENABLE, 116.51, 114.99, 117.715, 114.99, .20, I),
])
VIAS = Counter((net, (nm(x),nm(y))) for net,x,y in (
    (PCLK,115.25,120.50), (PCLK,119.48,122.53),
    (ENABLE,110.75,119.75), (ENABLE,117.715,114.99),
))


def label(obj):
    if obj.GetClass() == 'PAD':
        return obj.GetParentFootprint().GetReference()+'.'+obj.GetNumber()
    return f'{obj.GetNetname()} {obj.GetClass()} at {position(obj)}'


def position(obj):
    x,y = tuple(obj.GetPosition())
    return f'({x/1e6:g},{y/1e6:g})'


def measure(a,b):
    """Lower bound in integer nanometres on edge gap, using native shapes.

    Avoid PAD shape Distance(point). On rounded rectangles it can return a
    distance to the inner skeleton rather than the outer copper boundary.
    Limit search radius to 5 mm, well above every acceptance threshold.
    """
    lo, hi = 0, 5_000_000
    if not a.Collide(b, hi):
        return hi
    while hi > lo + 1:
        mid = (lo + hi)//2
        if a.Collide(b, mid):
            hi = mid
        else:
            lo = mid
    return lo


def physical(board, segments, vias):
    """Inspect both copper layers against all physical interference."""
    all_copper = list(board.GetPads()) + list(board.GetTracks())
    nearest = {}
    def accept(which, gap, limit, a, b):
        entry = (gap, f'{label(a)} to {label(b)}')
        nearest[which] = min(nearest.get(which,entry),entry)
        require(gap >= nm(limit), f'{which} {gap/1e6:g} mm {entry[1]}')
    for item in segments+vias:
        via = item.GetClass()=='PCB_VIA'
        for layer in (F,I):
            if not item.IsOnLayer(layer):
                continue
            a = item.GetEffectiveShape(layer)
            for q in all_copper:
                if not q.IsOnLayer(layer):
                    continue
                pad = q.GetClass()=='PAD'
                same = item.GetNetname()==q.GetNetname()
                if same and not (via and pad):
                    continue
                gap = measure(a, q.GetEffectiveShape(layer))
                if via and pad:
                    # Same-net lands are also prohibited for this off-pad study.
                    accept('via land to pad',gap,.20,item,q)
                    if layer == F and q.IsOnLayer(k.F_Mask):
                        expansion = max(0,q.GetSolderMaskExpansion(k.F_Mask))
                        accept('via land to F.Mask pad opening',gap-expansion,.20,item,q)
                if same:
                    continue
                if via:
                    annulus = (item.GetWidth(layer)-item.GetDrillValue())//2
                    accept('laser hole to unrelated copper',gap+annulus,.30,item,q)
                    if q.GetClass()=='PCB_TRACK':
                        accept('via land to unrelated trace',gap,.20,item,q)
                    if q.GetClass()=='PCB_VIA':
                        accept('via land to unrelated via land',gap,.20,item,q)
                else:
                    neck = item.GetNetname()==PCLK and item.GetWidth()==nm(.12) and (
                        pad and label(q) in ('U1301.P12','U1301.N13'))
                    key = 'P13 neck to P12 or N13' if neck else 'other track to unrelated copper'
                    accept(key,gap,.16 if neck else .20,item,q)
    for which,(gap,pair) in sorted(nearest.items()):
        print(f'{which}: {gap/1e6:.6f} mm {pair}')


def evaluate(parent, route):
    require(parent.GetCopperLayerCount()==route.GetCopperLayerCount()==6,'review layer count')
    require(not parent.Zones() and not route.Zones(),'planes or zones have changed')
    def pads(board):
        return Counter((label(o), o.GetNetname(), tuple(o.GetPosition()), tuple(o.GetSize()),
                        o.GetShape(), o.GetOrientationDegrees(), tuple(o.GetLayerSet().Seq()))
                       for o in board.GetPads())
    require(len(route.GetPads())==690 and pads(parent)==pads(route),'pad geometry/net mismatch')
    old = Counter(signature(t) for t in parent.GetTracks() if t.GetClass()=='PCB_TRACK')
    require(len(old)==len(parent.GetTracks())==43,'review baseline')
    traces = [t for t in route.GetTracks() if t.GetClass()=='PCB_TRACK']
    vias = [v for v in route.GetTracks() if v.GetClass()=='PCB_VIA']
    require(len(traces)+len(vias)==len(route.GetTracks()),'extra copper object')
    new = Counter(signature(t) for t in traces)
    # Account for the two replaced R308 segments before comparing all other copper.
    stub = track(ENABLE,118.40,114.99,118.10,114.99,.2)
    split = track(ENABLE,118.10,114.99,117.68,115.41,.2)
    joints = [track(ENABLE,118.40,114.99,117.715,114.99,.2),
              track(ENABLE,117.715,114.99,117.715,115.375,.2),
              track(ENABLE,117.715,115.375,117.68,115.41,.2)]
    require(new[stub]==new[split]==0 and all(new[t]==1 for t in joints),'enable tap changed')
    new.subtract(joints)
    new[split] += 1
    new[stub] += 1
    require(new==old+DELTAS,'unexpected trace set')
    require(Counter((v.GetNetname(),tuple(v.GetPosition())) for v in vias)==VIAS,
            'incorrect four via positions or nets')
    for v in vias:
        require(v.GetViaType()==k.VIATYPE_MICROVIA and v.TopLayer()==F and
                v.BottomLayer()==I and v.GetWidth(F)==v.GetWidth(I)==300000 and v.GetDrillValue()==100000,
                'incorrect F.Cu to In1.Cu laser geometry')
    added = [t for t in traces if signature(t) in DELTAS]
    physical(route, added, vias)
    print('Parent segments 43. Two R308 segments replaced by three. Nine added segments, four off-pad microvias.')
    con = route.GetConnectivity()
    for net,ball,members,track_count in (
            (PCLK,'P13',{'U1301.P13','R309.1','U304.4'},9),
            (ENABLE,'K3',{'U1301.K3','R308.1','U304.1'},10)):
        pad = route.FindFootprintByReference('U1301').FindPadByNumber(ball)
        group = list(con.GetConnectedItems(pad))
        require(all(o.GetNetname()==net for o in group),'incorrect island net '+net)
        require(Counter(o.GetClass() for o in group)==
                {'PAD':3,'PCB_VIA':2,'PCB_TRACK':track_count},'island copper mismatch '+net)
        require(Counter(label(o) for o in group if o.GetClass()=='PAD')==
                Counter(members),'wrong connected pads '+net)
        length = sum(hypot(t.GetStart().x-t.GetEnd().x,t.GetStart().y-t.GetEnd().y)
                     for t in added if t.GetNetname()==net)
        print(f'{net}: {length/1e6:.6f} mm added planar length, {", ".join(sorted(members))}')
    require(parent.GetConnectivity().GetUnconnectedCount(False)==406 and
            con.GetUnconnectedCount(False)==404, 'unexpected open items')
    print('KiCad native opens 406 -> 404. No return plane, SI proof or fabrication approval.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent',type=Path)
    parser.add_argument('study',type=Path)
    args=parser.parse_args()
    print('KiCad', k.GetBuildVersion())
    a,b = [k.LoadBoard(str(f.resolve(strict=True))) for f in (args.parent,args.study)]
    evaluate(a,b)


if __name__=='__main__':
    main()
