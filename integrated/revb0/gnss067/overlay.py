"""Apply u-blox UBX-22015849 R08 Table 10, notes 17–18, to Rev B0 only."""
from pin_connect_audit import pincoord
from revb0.erc_boundary_overlay import blocks
from sexpr_audit import center, children, one, parse, pt


def apply(raw, name, uid):
    if name != '11-gnss.kicad_sch':
        return raw

    nets = {'D2': 'GPS_RESERVED_D2_E2', 'E2': 'GPS_RESERVED_D2_E2',
            'F9': 'GPS_F9_LINK', 'G7': 'GPS_G7_LINK'}
    links = {'F9': ('R1103', 135.89), 'G7': ('R1104', 156.21)}
    if any(f'"{key}"' in raw for key in (*nets.values(), 'R1103', 'R1104')):
        raise ValueError('Review existing GNSS reserved-pin labels or links')

    sheet = parse(raw)
    receiver, = [s for s in children(sheet, 'symbol') if
                 any(p[1:3] == ['Reference', 'U1101'] for p in children(s, 'property'))]
    if (one(receiver, 'lib_id')[1] != 'the1darkj-A7-IO:MIA_M10Q' or
            center(one(receiver, 'at')) != (160.02, 157.48, 0) or one(receiver, 'mirror') or
            any(one(receiver, k) != [k, v] for k, v in
                [('in_bom', 'yes'), ('on_board', 'yes'), ('dnp', 'no')])):
        raise ValueError('Review U1101 symbol, placement or population')

    # Keep the family name visible. The type number pins the reviewed ROM version.
    props = {p[1]: p[2] for p in children(receiver, 'property')}
    if (props['Value'] != 'MIA-M10Q' or 'MPN' in props or 'Candidate type' in props or
            props['Footprint'] != 'Nuron_Packages016:UBLOX_MIA-M10Q_LGA_DRAFT'):
        raise ValueError('Review GNSS variant or land')
    anchor, = [line for line in raw.splitlines() if line.startswith(
        '(property "Footprint" "Nuron_Packages016:UBLOX_MIA-M10Q_LGA_DRAFT"')]
    for field, value in [('MPN', 'MIA-M10Q-00B'), ('Candidate type', 'MIA-M10Q-00B-02')]:
        item = anchor.replace('"Footprint"', f'"{field}"').replace(props['Footprint'], value)
        raw = raw.replace(anchor, anchor + '\n' + item)
    raw = raw.replace('the1darkj A7 - integrated MIA-M10Q GNSS pin-level draft',
                      'the1darkj Nuron B0 - MIA-M10Q GNSS draft').replace('(rev "A7 REVIEW")', '(rev "B0 REVIEW")')

    def pins(lib_id):
        symbol, = [s for s in children(one(sheet, 'lib_symbols'), 'symbol')
                   if s[1] == 'the1darkj-A7-IO:' + lib_id]
        return [pin for unit in children(symbol, 'symbol') for pin in children(unit, 'pin')]

    if [(one(p, 'number')[1], p[1], center(one(p, 'at'))) for p in pins('R')] != [
            ('1', 'passive', (-5.08, 0, 0)), ('2', 'passive', (5.08, 0, 180))]:
        raise ValueError('Review GNSS resistor symbol')
    module_pins = pins('MIA_M10Q')
    markers = [b for b in blocks(raw) if b.startswith('(no_connect ')]

    def key(item):
        return uid('gnss67/' + item)

    def wire(item, x, end, y):
        return (f'(wire (pts (xy {x} {y}) (xy {end} {y})) (stroke (width 0) '
                f'(type default)) (uuid {key(item + "/wire")}))')

    def label(item, net, x, y, left=False):
        angle, side = (180, 'right') if left else (0, 'left')
        return (f'(label "{net}" (at {x} {y} {angle}) (effects (font (size 0.7 0.7)) '
                f'(justify {side} bottom)) (uuid {key(item + "/label")}))')

    for pad, net in nets.items():
        pin, = [p for p in module_pins if one(p, 'number')[1] == pad]
        if one(pin, 'name')[1] != 'Reserved' or sum(p[1] == pad for p in children(receiver, 'pin')) != 1:
            raise ValueError('Review U1101 pin ' + pad)
        pos = pincoord(pin, center(one(receiver, 'at')))
        marker, = [m for m in markers if pt(one(parse(m), 'at')) == pos]
        x, y = (v / 10000 for v in pos)
        left = x < 160.02
        end = 127 if left else 193.04
        raw = raw.replace(marker, wire(pad, x, end, y) + '\n' + label(pad, net, end, y, left), 1)

    # Reuse the embedded resistor. The assembler rebinds project paths on every instance.
    additions = []
    for pad, (ref, y) in links.items():
        hidden = f'(at 224.79 {y} 0) (effects (font (size 0.9 0.9)) (hide yes))'
        additions.append(f'''(symbol (lib_id "the1darkj-A7-IO:R") (at 224.79 {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {key(ref)})
(property "Reference" "{ref}" (at 224.79 {y - 7.62:.2f} 0) (effects (font (size 0.9 0.9))))
(property "Value" "0R" (at 224.79 {y - 5.08:.2f} 0) (effects (font (size 0.9 0.9))))
(property "Footprint" "Nuron_Packages016:Panasonic_ERJ2G_Jumper_DRAFT" {hidden})
(property "MPN" "ERJ2GE0R00X" {hidden})
(pin "1" (uuid {key(ref + '/1')}))
(pin "2" (uuid {key(ref + '/2')}))
(instances (project "source" (path "/" (reference "{ref}") (unit 1)))))
{wire(ref + '/1', 219.71, 214.63, y)}
{label(ref, nets[pad], 214.63, y, left=True)}
{wire(ref + '/2', 229.87, 234.95, y)}
(global_label "GND" (shape passive) (at 234.95 {y} 0) (effects (font (size 0.65 0.65)) (justify left bottom)) (uuid {key(ref + '/gnd')}))''')

    old = 'RTC_O tied to GND; reserved balls deliberately unconnected. Passive GNSS antenna connected by short 50ohm coax.'
    note = ('RTC_O grounded. D2 joins E2. R1103 grounds F9 and R1104 grounds G7. '
            'Other reserved pins open. Passive GNSS antenna via 50 ohm coax.')
    anchor = '(text "' + old + '"'
    if raw.count(anchor) != 1:
        raise ValueError('Review GNSS sheet notes and insertion point')
    return raw.replace(anchor, '\n'.join(additions + ['(text "' + note + '"']))
