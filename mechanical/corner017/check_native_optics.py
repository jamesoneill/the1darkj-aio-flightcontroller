"""Verify the revised optical envelopes against the locked 40 mm KiCad study.

Run with KiCad 10.0.8's Python bindings, passing the board and geometry.json.
This checks courtyard containment, not optical fields or physical assembly fit.
"""
from pathlib import Path
import hashlib
import json
import math
import sys
import pcbnew as k

EXPECTED='5e407b676b13ed2c2079c311e97a550b450c2a0ccbde98acf18e273ae3b90575'

def require(ok,message):
    if not ok:raise ValueError(message)

def body_point(point):
    x,y=point.x/1e6-120,point.y/1e6-120
    return ((x-y)/math.sqrt(2),(x+y)/math.sqrt(2))

def enclosed(point,polygon):
    crosses=[(b[0]-a[0])*(point[1]-a[1])-(b[1]-a[1])*(point[0]-a[0])
             for a,b in zip(polygon,polygon[1:]+polygon[:1])]
    return min(crosses)>=-1e-8 or max(crosses)<=1e-8

def verify(board_path,geometry_path):
    require(k.GetBuildVersion()=='10.0.8','repeat native review for this KiCad version')
    report,=json.loads(geometry_path.read_text())
    require(hashlib.sha256(board_path.read_bytes()).hexdigest()==report['board']['sha256']==EXPECTED,
            'native proof is limited to the locked 40 mm return board')
    board=k.LoadBoard(str(board_path))
    optical={fp.GetReference():fp for fp in board.GetFootprints()
             if fp.GetReference() in ('U503','U504')}
    require(set(optical)=={'U503','U504'},'both optical footprints required')
    count=0
    for ref,fp in sorted(optical.items()):
        require(fp.GetLayer()==k.B_Cu,'unexpected sensor face')
        fp.BuildCourtyardCaches()
        courtyard=fp.GetCourtyard(fp.GetLayer())
        require(courtyard.OutlineCount()==1,'missing or multiple native courtyards')
        bbox=courtyard.BBox()
        lo,hi=bbox.GetOrigin(),bbox.GetEnd()
        native_box=[body_point(k.VECTOR2I(x,y)) for x,y in
                    [(lo.x,lo.y),(hi.x,lo.y),(hi.x,hi.y),(lo.x,hi.y)]]
        polygon=report['board']['optics'][ref]
        require(len(polygon)==4 and all(len(p)==2 and all(math.isfinite(v) for v in p)
                                       for p in polygon),'invalid envelope vertices')
        area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(polygon,polygon[1:]+polygon[:1]))
        require(abs(area)>1e-6,'degenerate envelope')
        for point in native_box:
            require(enclosed(point,polygon),ref+' envelope omits native courtyard bounding box')
            count+=1
        line=courtyard.COutline(0)
        for index in range(line.PointCount()):
            require(enclosed(body_point(line.CPoint(index)),polygon),ref+' omits native polygon')
        native_margin=report['model']['central_clear_radius']-max(math.hypot(*p) for p in native_box)
        reserved=report['model']['radial_budget_over_courtyards'][ref]
        calculated=report['model']['central_clear_radius']-max(math.hypot(*p) for p in polygon)
        require(math.isclose(reserved,calculated,abs_tol=1e-9),'reported margin disagrees with envelope')
        require(0<reserved<=native_margin,ref+' reserve is not conservative')
        print(ref,'reserved_mm',round(reserved,8),'native_bbox_margin_mm',round(native_margin,8))
    require(report['model']['release'] is False and report['model']['optical_qualification'] is False,
            'frame or optical approval must remain false')
    print('PASS',k.GetBuildVersion(),EXPECTED,count,'native bbox corners plus polygon vertices enclosed')
    print('HOLD: locked-board geometry containment only; no optical, motor, pack, strength or flight qualification')

if __name__=='__main__':
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
