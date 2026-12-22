"""Annotate only the six fitted passive supply paths reviewed for issue #15."""
import re

BEAD = '220R at 100MHz; 45mR max DCR'
SHEETS = {
    '02-regulated-power.kicad_sch': [('FB630', '+3V3_FC', '3V3_VIDEO', '#FLG630', '3V3 video bead 1A / DCR TBD')],
    '11-gnss.kicad_sch': [('FB1101', '+3V3_FC', '+3V3_GPS', '#FLG1101', 'GNSS VCC ferrite low DCR')],
    '07-four-esc.kicad_sch': [(f'R7{i}60', 'VBAT', f'E{i}_VDD', f'#FLG7{i}60', '0R VDD link') for i in range(1, 5)],
}


def apply(raw, name, integrated, blocks, uid):
    if name not in SHEETS:
        return raw
    # Reuse the same vendor library definition embedded in the existing FC drawing.
    flight = (integrated / '03-flight-imu.kicad_sch').read_text()
    library, = [b for b in blocks(flight) if b.startswith('(lib_symbols')]
    symbol, = [b for b in blocks(library) if re.match(r'\(symbol\s+"power:PWR_FLAG"', b)]
    if '"power:PWR_FLAG"' in raw:
        raise ValueError('Review existing power flag in ' + name)
    raw = raw.replace('(lib_symbols', '(lib_symbols\n' + symbol, 1)
    items = list(blocks(raw))
    for ref, upstream, downstream, flag, old_value in SHEETS[name]:
        idx, = [i for i, item in enumerate(items)
                if item.startswith('(symbol (lib_id') and f'(property "Reference" "{ref}"' in item]
        instance, left_wire, left_label, right_wire, right_label = items[idx:idx + 5]
        is_bead = ref.startswith('FB')
        footprint = 'Inductor_SMD:L_0805_2012Metric' if is_bead else 'Resistor_SMD:R_0402_1005Metric'
        mpn = 'BLM21PG221SN1D' if is_bead else 'ERJ2GE0R00X'
        required = ['(in_bom yes) (on_board yes) (dnp no)', f'(property "Value" "{old_value}"',
                    f'(property "Footprint" "{footprint}"']
        if not (all(marker in instance for marker in required) and
                left_label.startswith(f'(global_label "{upstream}" ') and
                right_label.startswith(f'(global_label "{downstream}" ') and
                all(w.startswith('(wire (pts ') for w in (left_wire, right_wire))):
            raise ValueError('Review fitted supply path at ' + ref)
        x, y = re.search(r'\(at ([\d.]+) ([\d.]+) 0\)', right_label).groups()
        if f'(xy {x} {y}))' not in right_wire:
            raise ValueError('Review supply label connection at ' + ref)
        updated = instance.replace(f'(property "Value" "{old_value}"', f'(property "Value" "{BEAD if is_bead else old_value}"')
        if '(property "MPN"' in updated:
            old_mpn = '' if is_bead else '0R'
            anchor = f'(property "MPN" "{old_mpn}"'
            if updated.count(anchor) != 1:
                raise ValueError('Review candidate MPN at ' + ref)
            updated = updated.replace(anchor, f'(property "MPN" "{mpn}"')
        else:
            land, = [line for line in updated.splitlines() if line.startswith('(property "Footprint"')]
            updated = updated.replace(land, land + '\n' + land.replace('"Footprint"', '"MPN"').replace(footprint, mpn))
        raw = raw.replace(instance, updated)
        # Place the power indicator directly on the reviewed downstream wire/label endpoint.
        at = f'(at {x} {y} 0)'
        hidden = f'{at} (effects (font (size 1 1)) (hide yes))'
        marker = f'''(symbol (lib_id "power:PWR_FLAG") {at} (unit 1) (in_bom no) (on_board no) (dnp no) (uuid {uid('source/'+ref)})
(property "Reference" "{flag}" {hidden})
(property "Value" "PWR_FLAG" {hidden})
(pin "1" (uuid {uid('source/'+ref+'/1')}))
(instances (project "source" (path "/" (reference "{flag}") (unit 1)))))'''
        raw = raw.replace(right_label, right_label + '\n' + marker)
    return raw
