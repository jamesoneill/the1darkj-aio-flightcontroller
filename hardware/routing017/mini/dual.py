"""Create one two-unit ESC switch per phase on a copy of the B0 sheet."""
import csv
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
LIBRARY = HERE / 'Mini017.kicad_sym'
MPN = 'SiA537EDJ-T1-GE3'
FOOTPRINT = 'Mini017:Vishay_SiA537EDJ_TRIAL'
SYMBOL = 'Mini017:SiA537EDJ'
# Only the original B0 blocks, preserving all labels, connections and pin UUIDs.
INSTANCE = re.compile(r'^\(symbol \(lib_id "The1DarkJ_ESC4:([PN])_MOS"\)[^\n]*\n'
                      r'(?:\(property [^\n]*\n){4}(?:\(pin [^\n]*\n){3}\(instances [^\n]*', re.M)


def once(raw, old, new):
    if raw.count(old) != 1:
        raise ValueError('Review ESC source at ' + old[:55])
    return raw.replace(old, new, 1)


def apply(raw: str) -> str:
    with (HERE / 'fets.csv').open(newline='', encoding='utf-8-sig') as stream:
        records = list(csv.DictReader(stream))
    pending = {r['reference']: r for r in records}
    if len(pending) != 24 or len(records) != 24:
        raise ValueError('Expected 12 discrete pairs')
    symbol = LIBRARY.read_text(encoding='utf-8').split('\n', 1)[1].strip()[:-1].strip()
    symbol = once(symbol, '(symbol "SiA537EDJ"', f'(symbol "{SYMBOL}"')
    start = raw.index('(symbol "The1DarkJ_ESC4:P_MOS"')
    end = raw.index('(symbol "The1DarkJ_ESC4:R"', start)
    if re.findall(r'^\(symbol "The1DarkJ_ESC4:(.*?)"', raw[start:end], re.M) != ['P_MOS', 'N_MOS']:
        raise ValueError('Review cached MOSFET definitions')
    raw = raw[:start] + symbol + '\n' + raw[end:]

    def convert(match):
        block, side = match.group(), match[1]
        ref, = re.findall(r'\(property "Reference" "(Q[1-4][0-2][12])"', block)
        row = pending.pop(ref)
        package = ref[:-1] + '1'
        unit, pins, value, old = (('1', '543', 'AO3401A P-CH', 'AO3401A') if side == 'P'
                                  else ('2', '216', 'IRLML6244 N-CH', 'IRLML6244TRPBF'))
        order = ''.join(row[f'old_{i}_to'] for i in '123')
        if (ref[-1] != unit or (row['merged_into'] or ref) != package or row['mpn'] != MPN
                or order != pins or block.count('(unit 1)') != 2 or
                '(in_bom yes) (on_board yes) (dnp no)' not in block or
                re.findall(r'\(pin "([0-9]+)"', block) != ['1', '2', '3']):
            raise ValueError('Review phase mapping for ' + ref)
        block = once(block, f'"The1DarkJ_ESC4:{side}_MOS"', f'"{SYMBOL}"')
        for field, src, dest in [('Reference', ref, package), ('Value', value, MPN), ('MPN', old, MPN)]:
            block = once(block, f'(property "{field}" "{src}"', f'(property "{field}" "{dest}"')
        land, = re.findall(r'\(property "Footprint" "([^"]+)"', block)
        block = once(block, f'"{land}"', f'"{FOOTPRINT}"')
        block = once(block, f'(reference "{ref}")', f'(reference "{package}")')
        block = block.replace('(unit 1)', f'(unit {unit})')
        return re.sub(r'\(pin "([123])"', lambda m: f'(pin "{order[int(m[1]) - 1]}"', block)

    raw = INSTANCE.sub(convert, raw)
    if pending:
        raise ValueError(f'Unmatched switches {sorted(pending)}')
    notes = {
        'AO3401A max': 'Trial SiA537EDJ-T1-GE3. Unit A is P-channel high side. Unit B is N-channel low side.',
        'IRLML6244 max': 'Both drains and exposed paddles connect to the motor phase. Verify gate drive and thermal limits.',
        'BB51 VDD is linked': 'Check BB51 supply tracking and P-channel turn-off during battery dips and braking.',
        'Pullups/pulldowns bias': 'Verify all 24 gate biases on reset and validate break-before-make timing.',
    }
    for prefix, revised in notes.items():
        text, = re.findall(r'^\(text "(' + re.escape(prefix) + r'[^"]*)"', raw, re.M)
        raw = once(raw, text, revised)
    return raw
