"""Compare two natively loaded boards. Only rotationally symmetric pads may turn 180 degrees."""
import pcbnew as k
from collections import Counter


def xy(p):
    return p.x, p.y


def shape(item):
    if item.GetClass() in ('PCB_TEXT', 'PCB_FIELD'):
        return ('text', item.GetText(), item.GetLayer(), xy(item.GetPosition()), xy(item.GetTextSize()),
                item.GetDrawRotation().AsDegrees() % 360, item.IsMirrored(), item.IsVisible(),
                item.GetHorizJustify(), item.GetVertJustify(), item.GetTextThickness())
    if item.GetClass() == 'PAD':
        if item.GetShape() not in (k.PAD_SHAPE_CIRCLE, k.PAD_SHAPE_RECT, k.PAD_SHAPE_ROUNDRECT):
            raise ValueError('Review pad symmetry')
        return ('pad', item.GetNumber(), item.GetNetname(), item.GetLayerSet().FmtHex(), xy(item.GetPosition()),
                item.GetShape(), xy(item.GetSize()), item.GetRoundRectCornerRadius(), item.GetOrientationDegrees() % 180)
    if item.GetClass() != 'PCB_SHAPE':
        raise ValueError('Unsupported graphic')
    kind = item.GetShape()
    if kind == k.SHAPE_T_POLY:
        points = tuple(map(xy, item.GetPolyPoints()))
    elif kind == k.SHAPE_T_RECT:
        points = tuple(sorted(map(xy, item.GetCorners())))
    elif kind == k.SHAPE_T_CIRCLE:
        points = xy(item.GetCenter()), item.GetRadius()
    elif kind == k.SHAPE_T_SEGMENT:
        points = xy(item.GetStart()), xy(item.GetEnd())
    else:
        raise ValueError('Unsupported geometry')
    return ('graphic', kind, item.GetLayer(), item.GetWidth(), item.GetFillMode(), points)


def world(board):
    records = Counter()
    for fp in board.GetFootprints():
        if fp.GetLayer() != k.B_Cu:
            continue
        for item in [*fp.Pads(), *fp.GraphicalItems(), *fp.GetFields()]:
            records[fp.GetReference(), shape(item)] += 1
    return records


def compare(b1, b2):
    old, new = world(b1), world(b2)
    if old != new:
        raise ValueError(f'Rear geometry changed: {list((old - new).keys())[:3]} / {list((new - old).keys())[:3]}')
    print('Identical physical positions:',Counter(x[1][0] for x in old.elements()))
