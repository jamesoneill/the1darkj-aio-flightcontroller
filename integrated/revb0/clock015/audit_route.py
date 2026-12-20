#!/usr/bin/python3
"""KiCad 10 native audit of the isolated issue 15 route and unresolved BGA exits.
Supply a pre-route placement board then the clock study. No write or refill.
Proof covers front tracks and through vias under native defaults. HDI is unassessed.
"""
import argparse
from collections import Counter
from math import dist, hypot
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew as k


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def rules(board):
    s = board.GetDesignSettings()
    return (s.m_NetSettings.GetDefaultNetclass().GetClearance(), s.m_TrackMinWidth,
            s.m_ViasMinSize, s.m_MinThroughDrill)


def footprints(board):
    found = {fp.GetReference(): fp for fp in board.GetFootprints()}
    check(len(found) == len(board.GetFootprints()), "nonunique reference")
    return found


def pose(obj):
    return tuple(obj.GetPosition()), obj.GetOrientationDegrees(), obj.GetLayer()


def padset(fp):
    return Counter((p.GetNumber(), pose(p), tuple(p.GetSize()), p.GetShape(),
                    p.GetNetname()) for p in fp.Pads())


def normalized(pads):
    return Counter((pin, pos, size, shape, path.rsplit('/', 1)[0].upper() + '/' +
                    path.rsplit('/', 1)[1] if path.startswith('/') else path)
                   for pin, pos, size, shape, path in pads.elements())


def schematic(board_path, xml=None):
    if xml is None:
        with TemporaryDirectory() as temp:
            sch = board_path.with_name('the1darkj-whoop-aio.kicad_sch').resolve(strict=True)
            output = Path(temp) / 'native.xml'
            subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format',
                            'kicadxml', '-o', str(output), str(sch)], check=True)
            return schematic(board_path, output)
    doc = ET.parse(xml)
    mpns, nets, nc = {}, {}, set()
    for c in doc.findall('components/comp'):
        ref = c.attrib['ref']
        check(ref not in mpns, 'duplicate XML reference '+ref)
        fields = c.findall("fields/field[@name='MPN']")
        check(len(fields) <= 1, 'duplicate MPN '+ref)
        mpns[ref] = c.findtext("fields/field[@name='MPN']")
    names = set()
    for n in doc.findall('nets/net'):
        name = n.attrib['name']
        check(name and name not in names, 'nonunique net '+name)
        names.add(name)
        nodes = n.findall('node')
        for q in nodes:
            pair = (q.attrib['ref'], q.attrib['pin'])
            check(pair not in nets, 'duplicate XML pin '+str(pair))
            # Native XML emits a literal slash within PB5's alternate name.
            # KiCad board files escape that precise slash on U1301.M15 only.
            if pair == ('U1301', 'M15'):
                check(name == 'unconnected-(U1301-PB5(JTDO/TRACESWO)-PadM15)',
                      'unexpected M15 no-connect')
                nets[pair] = 'unconnected-(U1301-PB5(JTDO{slash}TRACESWO)-PadM15)'
            else:
                nets[pair] = name
            if (len(nodes) == 1 and name.startswith('unconnected-(') and
                    'no_connect' in q.get('pintype', '').split('+')):
                nc.add(pair)
    return mpns, nets, nc


def preserved(old, new, schema):
    a, b = footprints(old), footprints(new)
    check(set(a) < set(b) and set(b)-set(a) == {'C313', 'R308', 'R309', 'U304'},
          'unexpected reference change')
    check(len(a) == 162 and len(old.GetPads()) == 679 and len(new.GetPads()) == 690,
          'baseline count changed')
    check(old.GetCopperLayerCount() == new.GetCopperLayerCount() == 6, 'layer count')
    check(not old.GetTracks() and not old.Zones() and not new.Zones(), 'nonlocal copper')
    check(rules(old) == rules(new) == (200000, 200000, 500000, 300000), 'rule change')
    mpns, nets, nc = schema
    numbered, migrated, loaded, blank = 0, set(), 0, 0
    for ref, fp in b.items():
        field = fp.GetFieldsText().get('MPN')
        check(field == mpns.get(ref), 'MPN mismatch ' + ref)
        loaded += bool(field)
        blank += field == ''
        for q in fp.Pads():
            pin = q.GetNumber()
            if not pin:
                check(not q.GetNetname(), 'unnumbered pad carries a net '+ref)
                continue
            numbered += 1
            check(q.GetNetname() == nets.get((ref, pin)), 'XML mismatch '+ref+'.'+pin)
    check((numbered, loaded, blank) == (676, 125, 28), 'placed pad or MPN total')
    renamed = 0
    for ref, before in a.items():
        after = b[ref]
        check(pose(before) == pose(after), 'pose changed '+ref)
        u, v = padset(before), padset(after)
        restored = Counter()
        for pin, pos, size, shape, name in u.elements():
            if pin and not name:
                pair = (ref, pin)
                check(pair in nc and pair not in migrated, 'invalid NC migration '+str(pair))
                migrated.add(pair)
                name = nets[pair]
            restored[(pin, pos, size, shape, name)] += 1
        u = restored
        check(normalized(u) == normalized(v), 'pad or net changed '+ref)
        renamed += sum((u-v).values())
    check(len(migrated) == 97, 'expected exactly 97 singleton no-connect names')
    print(f'Native XML matches {numbered} numbered pads including {len(migrated)} '
          f'formerly blank no-connects, 14 unnumbered pads remain blank, {loaded} MPNs '
          f'and {blank} empty MPN fields.')
    print(f'Preserved {len(a)} placements, 679 pad poses, sizes, shapes and net identities '
          f'after sheet path case normalization ({renamed} renamed pads).')


def key(p):
    return p.GetParentFootprint().GetReference() + '.' + p.GetNumber()


def islands(board):
    expected = {
        'U304.1': ('CAM_CLK_DISABLE', {'R308.1', 'U304.1'}, 5),
        'U304.2': ('DEC_SCLK', {'U303.9', 'U304.2'}, 9),
        'U304.3': ('GND', {'U1301.R15', 'C313.2', 'R309.2', 'U304.3'}, 12),
        'U304.4': ('CAM_PCLK', {'U304.4', 'R309.1'}, 4),
        'U304.5': ('3V3_AI_MAIN', {'U304.5', 'R308.2', 'C313.1', 'C1308.1'}, 13),
    }
    pads = {key(q): q for q in board.GetPads()}
    con = board.GetConnectivity()
    reached = Counter()
    for pin, (net, members, count) in expected.items():
        group = list(con.GetConnectedItems(pads[pin]))
        check(all(x.GetNetname() == net for x in group), 'net mismatch '+pin)
        actual = Counter(key(x) for x in group if x.GetClass() == 'PAD')
        check(actual == Counter(members), f'{pin} wrong island {actual}')
        tracks = [x for x in group if x.GetClass() == 'PCB_TRACK']
        check(len(tracks) == count and len(group) == count + len(members),
              f'{pin} unexpected copper')
        reached.update(x.m_Uuid.AsString() for x in tracks)
        length = sum(x.GetLength() for x in tracks)/1e6
        print(f'{net} island {count} tracks {length:.4f} mm ' + ', '.join(sorted(actual)))
    for pin, net in [('U1301.P13','CAM_PCLK'), ('U1301.K3','CAM_CLK_DISABLE')]:
        q = pads[pin]
        check(q.GetNetname() == net and len(con.GetConnectedItems(q)) == 1,
              'revisit unresolved endpoint '+pin)
    tracks = list(board.GetTracks())
    check(len(tracks) == len(reached) == 43 and
          reached == Counter(t.m_Uuid.AsString() for t in tracks), 'unaccounted copper')
    check(all(t.GetClass() == 'PCB_TRACK' and t.GetLayer() == k.F_Cu and
              t.GetWidth() == 200000 and t.GetLength() > 0 for t in tracks),
          'unexpected segment properties')
    check(con.GetUnconnectedCount(False) == 406, 'revisit expected opens')
    print('43 F.Cu segments at 0.20 mm, zero vias, 406 open connections.')
    return pads


def exits(board, pads):
    # Coordinates in 0.5 mm units relative to each pin. Both polygons have
    # 45 degree end triangles, the second also has two 2 x 1 rectangles.
    loops = {
        'P13': [('N13',0,-1), ('P14',1,0), ('R13',0,1), ('P12',-1,0)],
        'K3': [('J3',0,-1), ('K4',1,0), ('L4',1,1), ('M4',1,2),
               ('N3',0,3), ('M2',-1,2), ('L2',-1,1), ('K2',-1,0)]
    }
    clearance, width, via, _ = rules(board)
    for ball, loop in loops.items():
        target = pads['U1301.'+ball]
        cx, cy = tuple(target.GetPosition())
        points = []
        for name, dx, dy in loop:
            p = pads['U1301.'+name]
            xy = tuple(p.GetPosition())
            check(p.GetNetname() != target.GetNetname() and p.GetLayer() == k.F_Cu and
                  p.GetShape() == k.PAD_SHAPE_CIRCLE and tuple(p.GetSize()) == (250000,250000)
                  and xy == (cx + dx*500000, cy + dy*500000), 'revisit ring at '+name)
            points.append(xy)
        # The full-width trace centre cannot leave the loop of overlapping
        # forbidden disks. No legal through-via centre fits inside, since
        # a nearest vertex is at most half a rectangle diagonal away or the
        # circumradius of a right triangle in the end caps.
        pitch = max(dist(a,b) for a,b in zip(points,points[1:]+points[:1]))
        excluded = 2*(125000 + clearance + width/2)
        upper = 500000 if ball == 'P13' else hypot(500000,250000)
        need = 125000 + clearance + via/2
        check(pitch < excluded and upper < need, 'reassess escape '+ball)
        print(f'BLOCKED F.Cu / through via U1301.{ball}: max adjacent pitch {pitch/1e6:.5f} < '
              f'{excluded/1e6:.5f} mm trace exclusion diameter, nearest obstacle centre '
              f'<= {upper/1e6:.5f} < {need/1e6:.5f} mm through-via minimum separation.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('baseline', type=Path)
    ap.add_argument('board', type=Path)
    ap.add_argument('xml', type=Path, nargs='?', help='native XML, default export sibling schematic')
    args = ap.parse_args()
    before, study = [k.LoadBoard(str(path.resolve(strict=True)))
                     for path in (args.baseline, args.board)]
    print('KiCad', k.GetBuildVersion(), args.baseline.name, '->', args.board.name)
    preserved(before, study, schematic(args.board, args.xml))
    exits(study, islands(study))
    print('Local geometry and connectivity verified. Full-board DRC and release remain blocked.')


if __name__ == '__main__':
    main()
