"""Three local MIA-M10Q nets for the #17 study, using the #67 jumper option."""
import pcbnew as k

# Board coordinates in micrometres. U1101 is top-side and unrotated.
A, B = (122560, 109120), (124060, 109120)
ROUTES = {
    '/11-GNSS/GPS_RESERVED_D2_E2': (
        ('U1101', 'D2'), ('U1101', 'E2'),
        ((k.F_Cu, [(120060, 107120), (120060, 107620)]),)),
    '/11-GNSS/GPS_F9_LINK': (
        ('U1101', 'F9'), ('R1103', '1'),
        ((k.F_Cu, [(123560, 108120), (124504, 108120), (124527, 108143)]),)),
    '/11-GNSS/GPS_G7_LINK': (
        ('U1101', 'G7'), ('R1104', '1'),
        ((k.F_Cu, [(122560, 108620), A]),
         (k.In1_Cu, [A, B]),
         (k.F_Cu, [B, (124225, 109285), (124527, 109285)]))),
}


def vector(um):
    return k.VECTOR2I(um[0] * 1000, um[1] * 1000)


def terminals(board):
    pins = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            net = pad.GetNetname()
            if net in ROUTES:
                key = ref, pad.GetNumber()
                if key in pins or fp.GetLayer() != k.F_Cu or fp.IsDNP():
                    raise ValueError('GNSS population changed ' + str(key))
                pins[key] = pad
                if ref in ('R1103', 'R1104'):
                    if (fp.GetValue() != '0R' or fp.FindPadByNumber('2').GetNetname() != 'GND'):
                        raise ValueError('GNSS jumper changed ' + ref)
    if len(pins) != 6:
        raise ValueError('Unexpected GNSS endpoints')
    for net, (start, end, paths) in ROUTES.items():
        for key, where in ((start, paths[0][1][0]), (end, paths[-1][1][-1])):
            if key not in pins or pins[key].GetNetname() != net or pins[key].GetPosition() != vector(where):
                raise ValueError('GNSS pin pose or net changed ' + str(key))
    return pins


def apply(board):
    """Route to the jumper inputs. Ground-side connections remain separate."""
    pins = terminals(board)
    if any(t.GetNetname() in ROUTES for t in board.GetTracks()):
        raise ValueError('GNSS reserved connections already have copper')
    for net, (start, end, paths) in ROUTES.items():
        netinfo = pins[start].GetNet()
        for layer, points in paths:
            for p, q in zip(points, points[1:]):
                seg = k.PCB_TRACK(board)
                seg.SetStart(vector(p))
                seg.SetEnd(vector(q))
                seg.SetWidth(200000)
                seg.SetLayer(layer)
                seg.SetNet(netinfo)
                board.Add(seg)
        if end == ('R1104', '1'):
            for pos in (A, B):
                via = k.PCB_VIA(board)
                via.SetViaType(k.VIATYPE_MICROVIA)
                via.SetLayerPair(k.F_Cu, k.In1_Cu)
                via.SetPosition(vector(pos))
                via.SetWidth(300000)
                via.SetDrill(100000)
                via.SetNet(netinfo)
                board.Add(via)


def verify(board):
    """Verify both endpoints are on the same island in the reopened board."""
    pins = terminals(board)
    board.BuildConnectivity()
    cn = board.GetConnectivity()
    for net, (start, end, paths) in ROUTES.items():
        island = cn.GetConnectedItems(pins[start])
        contacts = [tuple(i.GetPosition()) for i in island if i.GetClass() == 'PAD']
        expected = [tuple(pins[key].GetPosition()) for key in (start, end)]
        if sorted(contacts) != sorted(expected) or any(i.GetNetname() != net for i in island):
            raise ValueError('Invalid GNSS island ' + net)
        count = sum(len(points)-1 for _, points in paths)
        nvias = 2 if end == ('R1104', '1') else 0
        if (sum(i.GetClass() == 'PCB_TRACK' for i in island) != count or
                sum(i.GetClass() == 'PCB_VIA' for i in island) != nvias):
            raise ValueError('Review changed GNSS route ' + net)
