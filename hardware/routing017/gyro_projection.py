"""Project the fitted gyro body onto copper and the opposite-face buck package."""
import pcbnew as k


def placed_rectangle(footprint, left, top, right, bottom):
    shape = k.SHAPE_POLY_SET()
    shape.NewOutline()
    for x, y in ((left, top), (right, top), (right, bottom), (left, bottom)):
        shape.Append(x, y)
    shape.Rotate(footprint.GetOrientation())
    shape.Move(footprint.GetPosition())
    return shape


def package_body(footprint, value, library_id, width, height):
    if (not footprint or footprint.GetValue() != value or
            footprint.GetFPIDAsString() != library_id):
        raise ValueError(f'Review the nominal package drawing for {value}')
    x, y = k.FromMM(width / 2), k.FromMM(height / 2)
    return placed_rectangle(footprint, -x, -y, x, y)


def escape_corridors(gyro):
    """Terminal-width outward fanout on F.Cu, only for a track on that pin's net."""
    corridors = {}
    for pad in gyro.Pads():
        if not pad.GetNumber():  # unnumbered paste apertures
            continue
        x, y = pad.GetFPRelativePosition()
        w, h = pad.GetSize()
        # KiCad rounds rotated points to the 1 nm coordinate grid.
        x, y = round(x / 100) * 100, round(y / 100) * 100
        left, right = x - w // 2, x + w // 2
        top, bottom = y - h // 2, y + h // 2
        if (pad.GetShape() != k.PAD_SHAPE_RECT or
                abs((pad.GetFPRelativeOrientation().AsDegrees() + 180) % 360 - 180) > 1e-7):
            raise ValueError('Review the changed gyro land geometry')
        # Extend past the nominal body edge so independently rotated polygon
        # edges do not leave a one-nanometre sliver inside the package.
        if abs(x) == 1_162_500 and (w, h) == (475_000, 250_000):
            if x < 0:
                left = -1_500_100
            else:
                right = 1_500_100
        elif abs(y) == 912_500 and (w, h) == (250_000, 475_000):
            if y < 0:
                top = -1_250_100
            else:
                bottom = 1_250_100
        else:
            raise ValueError('Review the changed gyro terminal row')
        corridor = placed_rectangle(gyro, left, top, right, bottom)
        corridors.setdefault(pad.GetNetname(), []).append((pad, corridor))
    return corridors


def intersection_area(left, right):
    result = k.SHAPE_POLY_SET()
    result.BooleanIntersection(left, right)
    return result.Area() / 1e12  # nm² -> mm²


def projection(board):
    gyro = board.FindFootprintByReference('U102')
    buck = board.FindFootprintByReference('U320')
    body = package_body(gyro, 'ICM-42688-P',
                        'The1DarkJ_B0_Flight016:TDK_ICM42688P_LGA14_DRAFT', 3, 2.5)
    converter = package_body(buck, 'TPS62823DLCR',
                             'Package_SON:Texas_VSON-HR-8_1.5x2mm_P0.5mm', 1.5, 2)
    if gyro.GetLayer() != k.F_Cu:
        raise ValueError('Review the IMU axes and its mounting face')
    overlap = intersection_area(body, converter) if gyro.GetLayer() != buck.GetLayer() else 0
    layers = list(board.GetEnabledLayers().CuStack())
    hits = []
    corridors = escape_corridors(gyro)
    # Report foreign surface copper separately from the IMU's own lands.
    # Each new component, via/track or filled zone is tested on its actual
    # layers. Only outward fanout on the actual terminal net may cross the body.
    def inspect(item, name):
        if not item.GetBoundingBox().Intersects(body.BBox()):
            return
        for layer in layers:
            if not item.IsOnLayer(layer):
                continue
            copper = k.SHAPE_POLY_SET()
            item.TransformShapeToPolygon(copper, layer, 0, 100, k.ERROR_OUTSIDE)
            net = item.GetNetname() if hasattr(item, 'GetNetname') else ''
            if layer == k.F_Cu and item.GetClass() in ('PCB_TRACK', 'PCB_ARC'):
                for pad, corridor in corridors.get(net, []):
                    if pad.GetEffectiveShape(layer).Collide(item.GetEffectiveShape(layer), 0):
                        copper.BooleanSubtract(corridor)
            if intersection_area(body, copper) > 0:
                hits.append((board.GetLayerName(layer), name, net))

    def inspect_drawing(item):
        if item.IsOnCopperLayer() and (not isinstance(item, k.PCB_TEXT) or item.IsVisible()):
            inspect(item, f'{item.GetClass()} {item.m_Uuid.AsString()}')

    for item in board.GetDrawings():
        inspect_drawing(item)
    for footprint in board.GetFootprints():
        for item in (*footprint.GraphicalItems(), *footprint.GetFields()):
            inspect_drawing(item)
        for pad in footprint.Pads():
            if footprint.GetReference() != 'U102' or pad.GetDrillSizeX():
                inspect(pad, f'{footprint.GetReference()}.{pad.GetNumber()}')
    for item in board.GetTracks():
        inspect(item, f'{item.GetClass()} {item.m_Uuid.AsString()}')
    for zone in board.Zones():
        if zone.GetIsRuleArea():
            continue
        if not zone.IsFilled() or zone.NeedRefill():
            raise ValueError('Refill all copper zones before checking the gyro')
        for layer in layers:
            if zone.IsOnLayer(layer) and intersection_area(body, zone.GetFilledPolysList(layer)) > 0:
                hits.append((board.GetLayerName(layer), f'zone {zone.m_Uuid.AsString()}', zone.GetNetname()))
    missing = [r for r in ('C201', 'C202', 'C203') if not board.FindFootprintByReference(r)]
    return overlap, sorted(hits), missing


def report(board):
    overlap, hits, missing = projection(board)
    status = 'HOLD' if overlap or hits or missing else 'no projected conflict or missing capacitor'
    print(f'U102 placement screen: {status}. Opposite-face U320 nominal body overlap '
          f'{overlap:.4f} mm². Foreign copper intersects on {len(hits)} item/layer pairs.')
    for layer, label, net in hits:
        print(f'  {layer} {label} {net}')
    if missing:
        print('  Unplaced bypass capacitors: ' + ', '.join(missing))
    return bool(overlap or hits or missing)
