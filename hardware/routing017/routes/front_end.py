"""Local SE2431L ground connections only. See Skyworks 202410L, figure 6."""
import pcbnew as k

# Local component-side coordinates in micrometres from the centre of pad 25.
GROUNDS = {'9': (1900, 400), '10': (1900, 0), '11': (1900, -400),
           '12': (1900, -800), '14': (800, -1400), '18': (-800, -1400)}


def ties(board):
    fp = board.FindFootprintByReference('U1006')
    if (fp is None or fp.IsDNP() or fp.GetValue() != 'SE2431L'
            or fp.GetLayer() not in (k.F_Cu, k.B_Cu)
            or fp.GetOrientationDegrees() % 90 != 0):
        raise ValueError('Review SE2431L package and orthogonal placement')
    pads = {p.GetNumber(): p for p in fp.Pads() if p.GetNetname() == 'GND'}
    if pads.keys() != GROUNDS.keys() | {'25'}:
        raise ValueError('Check U1006 ground assignment')
    paddle = pads['25']
    if (tuple(paddle.GetSize()) != (2700000, 1700000)
            or paddle.GetPosition() != fp.GetPosition()):
        raise ValueError('Review U1006 ground paddle')
    for num, (x, y) in GROUNDS.items():
        p = pads[num]
        if tuple(p.GetFPRelativePosition()) != (1000*x, 1000*(-y if fp.IsFlipped() else y)):
            raise ValueError('Review U1006 pin ' + num)
        # Each 0.20 mm bridge follows its narrow terminal straight into the paddle.
        delta = p.GetPosition() - paddle.GetPosition()
        sx = (delta.x > 0) - (delta.x < 0)
        sy = (delta.y > 0) - (delta.y < 0)
        step = (sx, 0) if abs(delta.x) > abs(delta.y) else (0, sy)
        end = p.GetPosition() - k.VECTOR2I(step[0]*600000, step[1]*600000)
        yield fp.GetLayer(), p, end


def apply(board):
    """Call on a newly placed board before general routing."""
    local = list(ties(board))
    for layer, pad, end in local:
        seg = k.PCB_TRACK(board)
        seg.SetLayer(layer)
        seg.SetWidth(200000)
        seg.SetStart(pad.GetPosition())
        seg.SetEnd(end)
        seg.SetNet(pad.GetNet())
        board.Add(seg)


def verify(board):
    """Check the six local ground bridges independently of any GND pour."""
    tracks = {(t.GetLayer(), t.GetWidth(), tuple(t.GetStart()), tuple(t.GetEnd()))
              for t in board.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == 'GND'}
    for layer, pad, end in ties(board):
        a, b = tuple(pad.GetPosition()), tuple(end)
        if (layer, 200000, a, b) not in tracks and (layer, 200000, b, a) not in tracks:
            raise ValueError('Missing direct U1006 ground bridge ' + pad.GetNumber())
