#!/usr/bin/python3
"""Independent off-pad HDI process screen for the four issue 16 camera vias.

Run with KiCad 10 pcbnew and a PCB path. No writes, supplier qualification or flight authority.
Source limits and exclusions are in PROCESS.md. Lengths are integer nanometres internally.
"""
from pathlib import Path
import argparse
from hashlib import sha256
from itertools import combinations
import math
import pcbnew as k

F, L2 = k.F_Cu, k.In1_Cu
EXPECTED = {
    (115250000, 120500000): 'CAM_PCLK',
    (119480000, 122530000): 'CAM_PCLK',
    (110750000, 119750000): 'CAM_CLK_DISABLE',
    (117715000, 114990000): 'CAM_CLK_DISABLE',
}


def need(value, why):
    if not value:
        raise ValueError(why)


def separation(a, b):
    """Cross-check both shape methods on the nearest pair. Do not use point distance on roundrects."""
    distance = a.GetClearance(b)
    low, high = -1, max(distance + 5000, 5000)
    need(a.Collide(b, high), 'unsupported clearance shape')
    while high - low > 1:
        gap = (low + high) // 2
        if a.Collide(b, gap):
            high = gap
        else:
            low = gap
    need(abs(low - distance) <= 3, 'shape distance and collision disagree')
    return min(low, distance)


def nearest(anchor, candidates):
    # Each item contains a copper shape, additional mask expansion and reference.
    dist, index = min((anchor.GetClearance(shape) - expand, i)
                      for i, (shape, expand, name) in enumerate(candidates))
    shape, expand, name = candidates[index]
    return min(dist, separation(anchor, shape) - expand), name


def pair(datum):
    d, label = datum
    return f'{d / 1e6:.6f} ({label})'


def check(board):
    need(board.GetCopperLayerCount() == 6 and board.GetDesignSettings().GetBoardThickness() == 800000,
         'review changed board build')
    need(not board.Zones(), 'revisit mask and plane clearance with zones')
    vias, tracks = [], []
    for item in board.GetTracks():
        if item.GetClass() == 'PCB_VIA':
            vias.append(item)
        else:
            need(item.GetClass() == 'PCB_TRACK' and item.GetLayer() in (F, L2), 'additional copper')
            tracks.append(item)
    need(len(vias) == 4 and len(tracks) == 53, 'revisit copper scope')
    need({tuple(v.GetPosition()): v.GetNetname() for v in vias} == EXPECTED, 'review laser positions and nets')
    bones = [x for x in board.GetDrawings() if x.GetLayer() == k.Edge_Cuts]
    need(len(bones) == 8 and all(x.GetShape() == k.SHAPE_T_SEGMENT for x in bones), 'review outline')
    rims = [(x.GetEffectiveShape(k.Edge_Cuts), 0, 'outline stroke') for x in bones]
    loops = [(p.GetEffectiveHoleShape(), 0, p.GetParentFootprint().GetReference())
             for p in board.GetPads() if p.GetDrillSizeX() > 0]
    need(len(loops) == 4, 'revisit mechanical drill scope')
    pads, masks = [], []
    for p in board.GetPads():
        ref = p.GetParentFootprint().GetReference() + '.' + p.GetNumber()
        for layer in (F, L2):
            if p.IsOnLayer(layer):
                shape = p.GetEffectiveShape(layer)
                pads.append((shape, 0, ref))
                if layer == F and p.IsOnLayer(k.F_Mask):
                    masks.append((shape, p.GetSolderMaskExpansion(k.F_Mask), ref))
    print('Nearest distances in mm. Pad mask uses the local radial expansion on front copper.')
    for v in sorted(vias, key=lambda e: tuple(e.GetPosition())):
        need(v.GetViaType() == k.VIATYPE_MICROVIA and (v.TopLayer(), v.BottomLayer()) == (F, L2),
             'requires one laser through the first dielectric')
        need(v.GetDrillValue() == 100000 and v.GetWidth(F) == v.GetWidth(L2) == 300000, 'laser geometry')
        need(v.IsTented(k.F_Mask), 'review exposed microvia')
        for layer in (F, L2):
            own = [t for t in tracks if t.GetLayer() == layer and t.GetNetname() == v.GetNetname()]
            need(any(tuple(v.GetPosition()) in (tuple(t.GetStart()),tuple(t.GetEnd())) for t in own),
                 'one end of laser not tied to its track')
        # Circular capture and target have equal XY geometry. Check both against
        # pads and tracks on their two layers. Include same-net pads to verify off-pad.
        land, drill = v.GetEffectiveShape(F), v.GetEffectiveHoleShape()
        other = [(t.GetEffectiveShape(t.GetLayer()), 0, t.GetNetname()) for t in tracks
                 if t.GetNetname() != v.GetNetname()]
        pad, mask, track = nearest(land, pads), nearest(land, masks), nearest(land, other)
        drill_copper, edge = nearest(drill, pads + other), nearest(drill, rims)
        need(pad[0] >= 200000 and mask[0] >= 90000, 'review laser to pad or opening')
        need(track[0] >= 200000 and drill_copper[0] >= 250000, 'laser to track or hole margin')
        need(edge[0] >= 355600 and nearest(drill, loops)[0] >= 250000, 'edge or mechanical drill clearance')
        x, y = tuple(v.GetPosition())
        print(f'{v.GetNetname()} ({x/1e6:.3f},{y/1e6:.3f}) land to pad {pair(pad)}, '
              f'opening {pair(mask)}, other trace {pair(track)}, hole to copper {pair(drill_copper)}, '
              f'hole to outline {pair(edge)}')
    gaps = []
    for a,b in combinations(vias, 2):
        pitch = math.dist(tuple(a.GetPosition()),tuple(b.GetPosition()))
        gap = pitch - (a.GetDrillValue() + b.GetDrillValue()) / 2
        need(gap >= 250000 and pitch >= 500000, 'laser pitch or land clearance')
        gaps.append(gap)
    print(f'Minimum laser hole-to-hole edge distance {min(gaps)/1e6:.6f} mm.')
    print('Four nominal, tented, off-pad F.Cu to In1.Cu lasers match this study. No manufacturing approval.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('board', type=Path)
    path = ap.parse_args().board.resolve(strict=True)
    print('KiCad', k.GetBuildVersion(), path.name, sha256(path.read_bytes()).hexdigest())
    check(k.LoadBoard(str(path)))


if __name__ == '__main__':
    main()
