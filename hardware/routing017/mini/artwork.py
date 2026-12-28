"""Nuron mini trial only. Update board artwork in place, preserving all footprint graphics."""
import pcbnew as k

# Both faces use the same top-view XY. The nose is the upper-left H1 corner.
# Reserve x103..119 (rear x103..104.85), y100..101.95 for legend.
ARROW = ((103.25, 100.27), (104.38, 100.38), (104.02, 100.74),
         (104.60, 101.32), (104.30, 101.62), (103.72, 101.04), (103.36, 101.40))

# x, y, rotation, glyph width. Motor labels sit outside the middle phase land.
INK = {
    'FRONT': (107.15, 100.90, 0, .95),
    'the1darkj': (114.05, 100.90, 0, 1.18),
    'M4': (100.90, 114.5, 90, .95), 'M2': (139.10, 114.5, -90, .95),
    'M3': (100.90, 124.5, 90, .95), 'M1': (139.10, 124.5, -90, .95),
}

# Keep underside optics and study details readable in the top-view drawing.
NOTES = {
    'DOWN FLOW + ToF': ('DOWN FLOW + ToF', 120, 129.60),
    'WHOOP AIO / B0 DRAFT': ('Nuron B0.3 / WHOOP AIO', 120, 142),
    'CONTROL ROUTING - NOT FOR FAB': ('PLACEMENT STUDY - NOT FOR FABRICATION', 120, 144),
}


def finish(board):
    """Apply once to the child board after placement, before saving and running DRC."""
    texts, arrows = [], []
    for item in board.GetDrawings():
        layer = item.GetLayer()
        if item.GetClass() == 'PCB_TEXT':
            name = item.GetText()
            if name in INK:
                if layer != k.F_SilkS:
                    raise ValueError('Review legend side for ' + name)
                x, y, angle, width = INK[name]
                item.SetPosition(k.VECTOR2I_MM(x, y))
                item.SetTextAngleDegrees(angle)
                item.SetTextSize(k.VECTOR2I_MM(width, 1))
                item.SetTextThickness(k.FromMM(.15))
                texts.append(name)
            elif name in NOTES:
                text, x, y = NOTES[name]
                item.SetLayer(k.Dwgs_User)
                item.SetMirrored(False)
                item.SetText(text)
                item.SetPosition(k.VECTOR2I_MM(x, y))
                texts.append(name)
        elif layer in (k.F_SilkS, k.B_SilkS) and item.GetClass() == 'PCB_SHAPE':
            if item.GetShape() != k.SHAPE_T_POLY or len(item.GetPolyPoints()) != 7:
                raise ValueError('Review unexpected board artwork')
            item.SetPolyPoints([k.VECTOR2I_MM(x, y) for x, y in ARROW])
            arrows.append(layer)
    if sorted(texts) != sorted(INK.keys() | NOTES.keys()) or set(arrows) != {k.F_SilkS, k.B_SilkS} or len(arrows) != 2:
        raise ValueError('Review changed trial legend or missing orientation arrow')
    return board
