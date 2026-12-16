"""Issue 15, U304 only. Provisional Nexperia SOT353-1 reflow land.
SOT353-1 package information, 15 November 2022, pp 1–3 and 74AUP1G125
Rev 11, p 3. See LAND.md for assumptions, limits and manufacturer URLs.
"""
import argparse
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

LIBRARY = "The1DarkJ_B0_Clock015"
NAME = "Nexperia_SOT353-1_74AUP1G125GW_DRAFT"
FOOTPRINT = LIBRARY + ":" + NAME
MPN = "74AUP1G125GW,125"
PATH = Path(__file__).resolve().parent / (LIBRARY + ".pretty") / (NAME + ".kicad_mod")
# Fig. 2. All dimensions in micrometres. Aperture dimensions are absolute.
SPAN = 1950
PITCH = 650
COPPER = (750, 400)
MASK = (850, 500)
PASTE = (650, 300)
# Board study clearance. See LAND.md. This is a local placement assumption.
COURTYARD = (3200, 2700)


def mm(um):
    return f"{um/1000:.3f}"


def uid(key):
    return str(uuid5(NAMESPACE_URL, f"{FOOTPRINT}/{key}"))


def margin(aperture):
    dx, dy = (a-c for a,c in zip(aperture,COPPER))
    if dx != dy or dx % 2:
        raise ValueError("Expected uniform integer margin per side")
    return mm(dx//2)


def render():
    lines = [
        f'(footprint "{NAME}" (version 20250114) (generator "pcbnew") (layer "F.Cu")',
        '  (descr "DRAFT U304 Nexperia 74AUP1G125GW,125 SOT353-1 Fig. 2 reflow 2022-11-15. Verify mask, stencil and assembly.")',
        '  (attr smd)',
    ]
    for key, value, y in (("Reference", "REF**", -1850), ("Value", MPN, 1850)):
        lines.append(f'  (property "{key}" "{value}" (at 0 {mm(y)}) (layer "F.Fab") (hide yes) '
                     f'(uuid {uid(key)}) (effects (font (size 0.5 0.5) (thickness 0.1))))')
    x, y = (mm(d//2) for d in COURTYARD)
    lines.append(f'  (fp_rect (start -{x} -{y}) (end {x} {y}) (stroke (width 0.05) '
                 f'(type default)) (fill none) (layer "F.CrtYd") (uuid {uid("court")}))')
    # Nominal 1.25 x 2.00 mm body. Chamfer denotes pin 1 on F.Fab.
    corners = [(-625,-700),(-325,-1000),(625,-1000),(625,1000),(-625,1000)]
    for i, ((x,y),(xx,yy)) in enumerate(zip(corners,corners[1:]+corners[:1])):
        lines.append(f'  (fp_line (start {mm(x)} {mm(y)}) (end {mm(xx)} {mm(yy)}) '
                     f'(stroke (width 0.1) (type default)) (layer "F.Fab") (uuid {uid(f"body{i}")}))')
    # Registration and printable mark size require supplier review.
    lines.append('  (fp_circle (center -0.975 -1.200) (end -0.900 -1.200) '
                 f'(stroke (width 0.12) (type default)) (fill solid) (layer "F.SilkS") (uuid {uid("mark")}))')
    # Component side, local X right, Y down. Pin 1 upper left.
    for number, (side,row) in enumerate([(-1,-1),(-1,0),(-1,1),(1,1),(1,-1)],1):
        lines.append(f'  (pad "{number}" smd rect (at {mm(side*SPAN//2)} {mm(row*PITCH)}) '
                     f'(size {mm(COPPER[0])} {mm(COPPER[1])}) (layers "F.Cu" "F.Paste" "F.Mask") '
                     f'(solder_mask_margin {margin(MASK)}) (solder_paste_margin {margin(PASTE)}) '
                     f'(solder_paste_margin_ratio 0) (uuid {uid(f"pad{number}")}))')
    return ("\n".join(lines)+"\n)\n").encode("utf-8")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Check the saved file without writing")
    opt = parser.parse_args()
    if opt.check:
        if PATH.read_bytes()!=render():
            raise SystemExit("U304 draft differs from generator")
    else:
        PATH.parent.mkdir(parents=True,exist_ok=True)
        PATH.write_bytes(render())
    print(FOOTPRINT)
