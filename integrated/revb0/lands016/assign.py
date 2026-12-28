"""Resolve the B0 project instances whose original libraries lack a local land."""
import csv
import hashlib
import json
from pathlib import Path

from sexpr_audit import parse, children, one
from revb0.erc_boundary_overlay import blocks

HERE = Path(__file__).resolve().parent
LIBS = {library: 'revb0/lands016/' + library + '.pretty'
        for library in ('Nuron_KiCad016', 'Nuron_Packages016')}


def sites():
    with (HERE / 'sites.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    indexed = {s['ref']: s for s in rows}
    if len(indexed) != len(rows) or len(rows) != 37:
        raise ValueError('Missing or duplicate land assignment')
    return indexed


def verify(libraries, plan):
    stock = json.loads((HERE / 'stock.json').read_text())
    for ref, row in plan.items():
        prefix, module = row['candidate'].split(':')
        file = HERE.parents[1] / libraries[prefix] / (module + '.kicad_mod')
        data = file.read_text(encoding='utf-8')
        if parse(data)[:2] != ['footprint', module]:
            raise ValueError('Footprint identity mismatch at ' + ref)
        if prefix == 'Nuron_KiCad016':
            if (module != row['previous'].split(':')[1] or
                    hashlib.sha256(data.encode()).hexdigest() != stock[row['previous']]):
                raise ValueError('Check changed stock geometry at ' + ref)
        elif not module.endswith('_DRAFT'):
            raise ValueError('Unexpected candidate status at ' + ref)


def apply(raw, sheet, plan):
    group = {ref: row for ref, row in plan.items() if row['sheet'] == sheet}
    if not group:
        return raw
    seen = set()
    for block in blocks(raw):
        if not block.startswith('(symbol '):
            continue
        part = parse(block)
        properties = children(part, 'property')
        fields = {p[1]: p[2] for p in properties}
        ref = fields['Reference']
        if ref not in group:
            continue
        s = group[ref]
        dnp = s['dnp'] == '1'
        if (ref in seen or len(properties) != len(fields) or
                fields['Value'] != s['value'] or fields.get('MPN', '') != s['mpn'] or
                fields['Footprint'] != s['previous'] or one(part, 'on_board')[1] != 'yes' or
                one(part, 'in_bom')[1] != ('no' if dnp else 'yes') or
                one(part, 'dnp')[1] != ('yes' if dnp else 'no')):
            raise ValueError('Review source or population change at ' + ref)
        field = '(property "Footprint" "' + s['previous'] + '"'
        if block.count(field) != 1:
            raise ValueError('Ambiguous land at ' + ref)
        update = block.replace(field, '(property "Footprint" "' + s['candidate'] + '"')
        raw = raw.replace(block, update, 1)
        seen.add(ref)
    if seen != group.keys():
        raise ValueError(f'Missing sites on {sheet}: {sorted(group.keys() - seen)}')
    return raw


def inventory_status(on_board, fp, file):
    if not on_board:
        return 'NOT_APPLICABLE'
    if not fp:
        return 'MISSING_FOOTPRINT'
    if file is None or not file.is_file():
        return 'MISSING_BUNDLED_GEOMETRY'
    if 'DRAFT' in fp.upper():
        return 'DRAFT_LAND_PATTERN'
    return 'BUNDLED_GEOMETRY_UNAPPROVED'
