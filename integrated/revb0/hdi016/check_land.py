#!/usr/bin/python3
"""Read-only KiCad 10 package screen for U1301. Run with --help. No fab approval."""
import argparse
import csv
from hashlib import sha256
import math
from pathlib import Path
import pcbnew as pcb

# ST DS14791 Rev 11 Fig. 7 p. 81. Viewed from the marked top, A1 upper left.
# A dot means absent. NC is a real ball and must still have a land.
GRID = """
A PDR_ON OTG2_ID OTG2_HSDM NC OTG1_HSDM OTG1_TXRTUNE PH0-OSC_IN PC8 PC10 PC12 PE13 PE7 PE9 PE0 VSS
B PC15-OSC32_OUT BOOT0 OTG2_HSDP OTG1_ID OTG1_HSDP VDD33USB PH1-OSC_OUT PC9 PC11 PH2 PE12 PD1 PE10 PE1 PE2
C PC14-OSC32_IN NRST NC . . . . . . . . . PD8 PB0 PE3
D VBAT PWR_ON . VDDA18USB OTG2_TXRTUNE UCPD1_CC1 UCPD1_CC2 VDDIO4 VSS PE14 PE15 PE8 . PN1 PB6
E V08CAP PC13 . VDDA18AON . . . . . . . PB7 . PN4 PN8
F VDDA18PMU VSSAPMU VFBSMPS VSSAON . . . . . . . VDD . PN7 PN5
G VSSSMPS VSSSMPS VSSSMPS . . . . . . . . VDD . PN9 PN6
H VLXSMPS VLXSMPS VLXSMPS . . . . . . . . VDD . PN10 PN2
J VDDSMPS VDDSMPS VDDSMPS . . . . . . . . VSS . PN11 PN0
K PF4 PF10 PF5 VDDA18PLL . . . . . . . VDDIO3 . PN12 PN3
L PF2 PF14 . PF3 . . . . . . . VDDIO3 . PB4 PA15
M PF15 PF7 . VSS VDDCORE VDDCORE VDDCORE VDDCORE VDDCORE VSS PA8 VSS . PG2 PB5
N PF8 PF11 PF13 . . . . . . . . . PB12 PB11 PB10
P PF12 VREF+ VSSA CSI_D1N CSI_CKN CSI_D0N CSI_REXT VDDCSI PG14 PA12 PA9 PA2 PA6 PA1 PG10
R VSS VREF- VDDA18ADC CSI_D1P CSI_CKP CSI_D0P VDDA18CSI PA14 PA13 PA11 PA10 PA5 PG13 PA0 VSS
"""
NAME = 'STM32N657Z0H3Q_VFBGA142_DRAFT'
LIBRARY = 'the1darkj-RevB0-AI'
PITCH = 500000  # KiCad internal units are nanometres.
LAND = 250000   # Inherited draft dimension. ST Table 132 does not give a PCB land.
HALF_BODY = 4000000


def require(ok, why):
    if not ok:
        raise ValueError(why)


def ballout():
    result = {}
    rows = GRID.strip().splitlines()
    require(len(rows) == 15, 'B0GM row count')
    for j, line in enumerate(rows):
        row, *cells = line.split()
        require(row == 'ABCDEFGHJKLMNPR'[j] and len(cells) == 15, 'matrix row '+row)
        for i, name in enumerate(cells):
            if name != '.':
                result[row + str(i+1)] = (name, (i-7)*PITCH, (j-7)*PITCH)
    require(len(result) == 142, 'Check VFBGA142 transcription')
    return result


def logical(csv_path):
    source = ballout()
    with csv_path.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == 142 and set(r['ball'] for r in rows) == set(source),
            'Pin map does not match the package positions')
    nets = {}
    for r in rows:
        key = r['ball']
        # The project adds parenthesised oscillator and debug function aliases.
        name = r['physical_pin_name'].split('(', 1)[0]
        require(name == source[key][0], 'Name mismatch '+key)
        net = r['schematic_net']
        if not net:
            require(r['note'] == 'EXPLICIT_NC', 'Unexpected unnamed pin '+key)
        nets[key] = net
    require(nets['K3'] == 'CAM_CLK_DISABLE' and nets['P13'] == 'CAM_PCLK',
            'Revisit camera mapping')
    return nets


def inspect(fp, nets=None, mask_um=250, paste_um=250):
    require(fp is not None, 'Missing part')
    require(fp.GetValue() == 'STM32N657Z0H3Q' and fp.GetReference() == 'U1301',
            'Wrong U1301 identity')
    require(str(fp.GetFPID().GetLibItemName()) == NAME, 'Wrong footprint')
    require(fp.GetLayer() == pcb.F_Cu and fp.GetOrientationDegrees() == 0,
            'Revisit side or rotation against marked top view')
    if nets is not None:
        require(str(fp.GetFPID().GetLibNickname()) == LIBRARY, 'Wrong PCB library')
    origin = fp.GetPosition()
    def local(point):
        return point.x-origin.x, point.y-origin.y
    graphics = [s for s in fp.GraphicalItems() if isinstance(s, pcb.PCB_SHAPE)]
    outlines = [(local(s.GetStart()),local(s.GetEnd())) for s in graphics
                if s.GetShape()==pcb.SHAPE_T_RECT and s.GetLayer()==pcb.F_Fab]
    require(outlines == [((-HALF_BODY,)*2,(HALF_BODY,)*2)], 'Body outline')
    require(any(s.GetShape()==pcb.SHAPE_T_CIRCLE and s.GetLayer()==pcb.F_SilkS
                and max(local(s.GetCenter())) < -HALF_BODY for s in graphics),
            'No upper-left A1 marker')
    balls = ballout()
    pads = list(fp.Pads())
    require(len(pads) == 142 and {p.GetNumber() for p in pads} == set(balls), 'Land set')
    for pad in pads:
        key = pad.GetNumber()
        require(local(pad.GetPosition()) == balls[key][1:], 'Coordinate '+key)
        require(set(pad.GetLayerSet().Seq()) == {pcb.F_Cu,pcb.F_Mask,pcb.F_Paste}
                and pad.GetAttribute() == pcb.PAD_ATTRIB_SMD
                and pad.GetShape(pcb.F_Cu) == pcb.PAD_SHAPE_CIRCLE, 'Land shape '+key)
        require(tuple(pad.GetSize(pcb.F_Cu)) == (LAND, LAND), 'Land diameter '+key)
        require(LAND + 2*pad.GetSolderMaskExpansion(pcb.F_Cu) == mask_um*1000,
                'Mask diameter '+key)
        require(all(LAND + 2*v == paste_um*1000 for v in pad.GetSolderPasteMargin(pcb.F_Cu)),
                'Paste diameter '+key)
        if nets is not None:
            name = pad.GetNetname()
            if nets[key]:
                require(name == nets[key], 'Wrong net '+key)
            else:
                require(name.startswith('unconnected-(U1301-') and name.endswith('-Pad'+key+')'),
                        'Wrong no-connect '+key)
    return pads


def microvia_geometry(board, pads, mask_um):
    """Measure front copper and mask geometry, independent of nominal stack-up."""
    output = []
    for via in board.GetTracks():
        if not isinstance(via, pcb.PCB_VIA) or via.GetViaType() != pcb.VIATYPE_MICROVIA:
            continue
        if via.TopLayer() != pcb.F_Cu:
            continue
        pos = tuple(via.GetPosition())
        near, ball = min((math.dist(pos,tuple(p.GetPosition())),p.GetNumber()) for p in pads)
        if near > 1000000:
            continue
        dia = via.GetWidth(pcb.F_Cu)
        hole = via.GetDrillValue()
        cu = near - (LAND + dia)/2
        mask = near - (mask_um*1000 + dia)/2
        require(cu > 0 and mask > 0, 'Review via over land or mask opening '+ball)
        require(0 < hole < dia and via.BottomLayer()==pcb.In1_Cu, 'Check local via construction')
        output.append((via.GetNetname(), pos, ball, cu, mask, (dia-hole)/2))
    for net,pos,ball,cu,mask,ring in sorted(output):
        print(f'Local L1–L2 via {net} at ({pos[0]/1e6:g}, {pos[1]/1e6:g}) mm, nearest {ball}, '
              f'Cu gap {cu/1e6:.5f}, mask-opening-to-via-land {mask/1e6:.5f}, '
              f'nominal radial ring {ring/1e6:.5f} mm')
    return output


def check_corridor(board, pads):
    """Measure the P13 diagonal against every other covered land on the top."""
    centres = {p.GetNumber(): tuple(p.GetPosition()) for p in pads}
    origin = centres['P13']
    target = (origin[0] - PITCH, origin[1] - PITCH)
    lines = [t for t in board.GetTracks() if t.GetClass() == 'PCB_TRACK'
             and t.GetLayer() == pcb.F_Cu and t.GetNetname() == 'CAM_PCLK'
             and {tuple(t.GetStart()), tuple(t.GetEnd())} == {origin, target}]
    require(len(lines) == 1, 'Expected P13 diagonal to N12 vacancy')
    width = lines[0].GetWidth()
    require(width == 120000, 'Review new P13 width')
    dx, dy = target[0]-origin[0], target[1]-origin[1]
    radial = {}
    for key, (x, y) in centres.items():
        if key == 'P13':
            continue
        proj = ((x-origin[0])*dx + (y-origin[1])*dy) / (dx*dx + dy*dy)
        frac = max(0., min(1., proj))
        radial[key] = math.dist((x,y), (origin[0]+frac*dx, origin[1]+frac*dy))
    closest = min(radial.values())
    require({k for k,r in radial.items() if r == closest} == {'P12','N13'},
            'Review changed P13 neighbours')
    clearance = 160000  # scoped P13 design choice, nm
    gap = closest - (LAND+width)/2
    limit = 2*(closest-clearance) - width
    require(gap >= clearance, 'P13 clearance violation')
    print(f'P13 to P12 and N13 gap {gap/1e6:.5f} mm, clearance 0.160 mm, '
          f'drawn reserve {(gap-clearance)/1000:.2f} µm, limiting land Ø{limit/1e6:.5f} mm.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='review project directory')
    parser.add_argument('--board', type=Path, help='explicit routed study, otherwise clock parent')
    parser.add_argument('--mask-um', type=int, default=250, help='expected board aperture diameter in µm')
    parser.add_argument('--paste-um', type=int, default=250, help='expected board paste diameter in µm')
    parser.add_argument('--local-microvias', type=int, help='expected count of front laser vias within 1 mm of a ball')
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    lib = root/'integrated'/(LIBRARY+'.pretty')
    src = lib/(NAME+'.kicad_mod')
    chip = root/'integrated/revb0/13-ai-n657-pinmap.csv'
    path = args.board or root/'hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb'
    print('KiCad',pcb.GetBuildVersion())
    for item in (src,chip,path):
        print(item.name, sha256(item.read_bytes()).hexdigest())
    nets = logical(chip)
    library = pcb.FootprintLoad(str(lib),NAME)
    inspect(library)
    board = pcb.LoadBoard(str(path.resolve(strict=True)))
    fp, = [x for x in board.GetFootprints() if x.GetReference() == 'U1301']
    pads = inspect(fp,nets,args.mask_um,args.paste_um)
    print('Checked 142 top-view positions, package outline 8×8, span 7×7 and pitch 0.50 mm.')
    print(f'Board Cu Ø0.250 mm. Mask Ø{args.mask_um/1000:g} mm. Paste Ø{args.paste_um/1000:g} mm. '
          f'Nominal mask web {(500-args.mask_um)/1000:g} mm.')
    local = microvia_geometry(board,pads,args.mask_um)
    if args.local_microvias is not None:
        require(len(local)==args.local_microvias,'Review local via count')
    if local:
        check_corridor(board, pads)
    print('PASS inherited land geometry and assignment. Manufacturing qualification withheld.')


if __name__ == '__main__':
    main()
