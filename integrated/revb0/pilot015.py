"""Issue 15. Apply only to B0. Retain the archived A5 inputs bit for bit."""
from sexpr_audit import parse, children

FC = '03-flight-imu.kicad_sch'
POWER = '02-regulated-power.kicad_sch'
VIDEO = 'VIDEO_EN'
PARKED = 'FC_VIDEO_DISABLE'
DNP = ('Q620', 'R623', 'R624')
IDS = ('fbac7c60-8e6f-5ea3-8883-bd3a456d4ad1', '67c7cba3-e6d4-533b-aac0-8f49e8cf795d')


def require(ok, reason):
    if not ok:
        raise ValueError('Pilot enable isolation: ' + reason)


def apply(raw, name):
    if name not in (FC, POWER):
        return raw
    tree = parse(raw)
    labels = children(tree, 'global_label')
    if name == FC:
        old = [label for label in labels if label[1] == VIDEO]
        found = [u[1] for label in old for u in children(label, 'uuid')]
        require(len(old) == 2 and sorted(found) == sorted(IDS), 'PB8/R105 anchors changed')
        require(not any(label[1] == PARKED for label in labels), 'unexpected existing net')
        # Reuse the exact stubs, label anchor locations and identity.
        prefix = '(global_label "' + VIDEO + '"'
        require(raw.count(prefix) == 2, 'unexpected label representation')
        return raw.replace(prefix, '(global_label "' + PARKED + '"')
    for ref in (*DNP, 'R622', 'U620'):
        hits = [s for s in children(tree, 'symbol')
                if ['Reference', ref] in [p[1:3] for p in children(s, 'property')]]
        require(len(hits) == 1, 'missing or repeated ' + ref)
        part = hits[0]
        for k, expected in (('dnp', ref in DNP), ('in_bom', ref not in DNP), ('on_board', True)):
            require(children(part, k) == [[k, 'yes' if expected else 'no']], ref + ' ' + k)
    require(sum(label[1] == VIDEO for label in labels) == 3 and
            sum(label[1] == PARKED for label in labels) == 1, 'boost labels changed')
    old = ('VIDEO_EN pulled to VBAT by R622, so video defaults ON. Q620/R623/R624 are DNP: '
           'optional FC-driven disable AFTER fail-safe policy review.')
    require(raw.count(old) == 1, 'unexpected power note')
    return raw.replace(old, 'R622 pulls VIDEO_EN to VBAT. Reserve PB8. Keep Q620, R623 and R624 unpopulated.')
