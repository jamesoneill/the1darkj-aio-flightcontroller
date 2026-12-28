"""Read-only survey of footprint artwork and project library resolution in native KiCad."""
from pathlib import Path

import pcbnew as k

from route_controls import BOARD, CAD, PARENT
from legend import SOURCES
from sexpr_audit import parse, children, one
from u1701_cluster import apply
from gyro_cluster import place
from assembly_legend import finish
from rear import canonical_rear
from audit_rear import compare
from route_controls import placement, ROOT
import tempfile
import sys

sys.path.insert(0, str(ROOT / 'mechanical/corner017'))
from frame import extract


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def resolved(table):
    data = parse(table.read_text(encoding='utf-8'))
    libs = {}
    for entry in children(data, 'lib'):
        name, uri = one(entry, 'name')[1], one(entry, 'uri')[1]
        need(name not in libs and uri.startswith('${KIPRJMOD}/'), f'Review library {name}')
        libs[name] = (table.parent / uri.split('/', 1)[1]).resolve(strict=True)
    return libs


def check_libraries():
    for filename in ('fp-lib-table', 'sym-lib-table'):
        original = resolved(CAD / filename)
        child = resolved(BOARD.parent / filename)
        if filename == 'fp-lib-table':
            need(child.pop('MountingHole') == (BOARD.parent / 'footprints/MountingHole.pretty').resolve(),
                 'Missing local NPTH geometry')
        need(original.keys() == child.keys(), f'Changed aliases in {filename}')
        for alias, directory in original.items():
            if filename == 'sym-lib-table' or not any(key.startswith(alias + ':') for key in SOURCES):
                need(child[alias] == directory, f'Unrelated source changed: {alias}')
                continue
            modules = {m.name for m in directory.glob('*.kicad_mod')}
            need(modules == {m.name for m in child[alias].glob('*.kicad_mod')}, f'Library contents: {alias}')
            for name in modules:
                old, new = [p.joinpath(name).read_text(encoding='utf-8') for p in (directory, child[alias])]
                fpid = alias + ':' + Path(name).stem
                if fpid in SOURCES:
                    need(old != new, f'Missing artwork variant {fpid}')
                    need(k.FootprintLoad(str(child[alias]), Path(name).stem) is not None,
                         f'KiCad cannot load {fpid}')
                    need(children(parse(old),'pad') == children(parse(new),'pad'), f'Changed library copper at {fpid}')
                else:
                    need(old == new, f'Changed sibling footprint {fpid}')


def by_ref(source):
    return {next(p[2] for p in children(f, 'property') if p[1] == 'Reference'): f
            for f in children(parse(source), 'footprint')}


def check_physical():
    parent = by_ref(canonical_rear(finish(place(apply(PARENT.read_text(encoding='utf-8'))))))
    child = by_ref(BOARD.read_text(encoding='utf-8'))
    need(parent.keys() == child.keys(), 'Changed footprint population')
    for ref, old in parent.items():
        new = child[ref]
        if old[1] not in SOURCES:
            need(old == new, f'Changed unrelated footprint {ref}')
            continue
        def unchanged(fp):
            # Keep all pads, pose, FPIDs, non-legend layers, fields and package attributes.
            # R1803's printed reference is checked as text on the physical child below.
            out = []
            for row in fp:
                if isinstance(row, list):
                    if row[0] in ('fp_line', 'fp_circle') and one(row, 'layer')[1] in (
                            'F.SilkS', 'B.SilkS', 'F.Fab', 'B.Fab'):
                        continue
                    if ref == 'R1803' and row[:2] == ['property', 'Reference']:
                        continue
                out.append(row)
            return out
        need(unchanged(old) == unchanged(new), f'Changed physical data or assembly fields at {ref}')


def check_print(board):
    # KiCad stores dimensions in nm. Allow 5 nm at a nominal 0.150 mm boundary.
    limit = 149995
    circles = {'Q2801', 'Q2802', 'U1501', 'TP1501', 'TP1601'}
    checked = set()
    for ink, copper, mask in ((k.F_SilkS, k.F_Cu, k.F_Mask), (k.B_SilkS, k.B_Cu, k.B_Mask)):
        drawings = []
        pads = []
        monitored = []
        for fp in board.GetFootprints():
            ref = fp.GetReference()
            own = [p for p in fp.Pads() if p.IsOnLayer(copper) and p.GetNumber()]
            for pad in own:
                growth = max(0, pad.GetSolderMaskExpansion(mask)) if pad.IsOnLayer(mask) else 0
                pads.append((ref + '.' + pad.GetNumber(), pad.GetEffectiveShape(copper), growth))
            for item in [*fp.GraphicalItems(), fp.Reference(), fp.Value()]:
                if item.GetLayer() != ink or (hasattr(item, 'IsVisible') and not item.IsVisible()):
                    continue
                shape = item.GetEffectiveShape(ink)
                if item.GetClass() == 'PCB_SHAPE' and fp.GetLayer() == copper:
                    for p in own:
                        need(not shape.Collide(p.GetEffectiveShape(copper), limit), f'Silk to own pad {ref}.{p.GetNumber()}')
                    if ref in circles:
                        need(item.GetShape() == k.SHAPE_T_CIRCLE and item.GetWidth() >= 150000,
                             f'Missing ring or pin-one artwork at {ref}')
                        monitored.append((ref, len(drawings)))
                if ref == 'R1803' and item.GetClass() == 'PCB_FIELD' and item.GetText() == ref:
                    need(item.IsMirrored() and item.GetTextHeight() >= 1000000 and
                         item.GetTextThickness() >= 150000, 'R1803 rear label')
                    monitored.append((ref, len(drawings)))
                drawings.append((ref, shape))
        drawings.extend(('board', d.GetEffectiveShape(ink)) for d in board.GetDrawings() if d.GetLayer() == ink)
        for ref, index in monitored:
            need(ref not in checked, f'Ambiguous identifying mark {ref}')
            checked.add(ref)
            shape = drawings[index][1]
            for name, pad, growth in pads:
                need(not shape.Collide(pad, limit + growth), f'{ref} too close to {name} pad or mask')
            for i, (name, other) in enumerate(drawings):
                if i != index:
                    need(not shape.Collide(other, limit), f'{ref} identifying mark too close to {name} ink')
    need(checked == circles | {'R1803'}, 'Missing identifying mark or rear reference')
    print('All own graphic-to-pad spacings meet the 0.15 mm screen. Five rings/marks and the R1803 '
          'reference also clear same-face pads, openings and other printed ink by 0.15 mm.')


if __name__ == '__main__':
    check_libraries()
    check_physical()
    board = k.LoadBoard(str(BOARD))
    check_print(board)
    with tempfile.TemporaryDirectory() as tmp:
        before = Path(tmp) / 'original-axes.kicad_pcb'
        before.write_text(placement(PARENT.read_text(encoding='utf-8')), encoding='utf-8')
        compare(k.LoadBoard(str(before)), board)
    original, child = extract(PARENT), extract(BOARD)
    for key in ('outline', 'mounts', 'optics', 'phase_pads'):
        need(original[key] == child[key], 'Changed mechanical interface ' + key)
    need(len(child['arrows']) == 2 and child['front_offset_deg'] == 0, 'Review H1 arrows')
    print('Both FRONT arrows point to H1. Outline, mounts, optics and phase pads preserved.')
    print(f'KiCad {k.GetBuildVersion()}. Project libraries resolve, schematic assignments and footprint copper preserved.')
