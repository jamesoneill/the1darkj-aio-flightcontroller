"""Export a separate, editable schematic matching the package study."""
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

from model import CAD, HERE, LIB, MOUNTS, ROOT, check, k, read_xml, rows
from dual import apply

sys.path.insert(0, str(ROOT/'integrated'))
from revb0.erc_boundary_overlay import blocks

SCHEMATIC = CAD.parent/'the1darkj-whoop-aio.kicad_sch'


def passive_choices(changes):
    evidence = {r['reference']: r for r in rows(HERE/'candidates.csv')}
    for row in rows(HERE/'passives.csv'):
        r = row['reference']
        file = changes[r].name if r in changes else ''
        candidate = evidence.get(r, {})
        mpn = ''
        if not file:
            state = 'baseline'
        elif row['file'] != file:
            state = 'larger_case_hold'
        elif row['trial_mpn']:
            state, mpn = row['status'], row['trial_mpn']
        elif candidate.get('evidence') in ('family_land', 'part_land') and candidate['file'] == file:
            state, mpn = candidate['evidence'], candidate['candidate_mpn']
        else:
            state = 'open'
        yield r, file, state, mpn


def localized_table(out, source, footprints=None):
    # Bundle only lands actually in use. Keep symbols with their source libraries.
    is_fp = footprints is not None
    table = 'fp-lib-table' if is_fp else 'sym-lib-table'
    lines = (source/table).read_text().strip().splitlines()
    result = [lines[0]]
    used = set()
    mini = LIB if is_fp else HERE/'Mini017.kicad_sym'
    local = ' (lib (name "Mini017") (type "KiCad") (uri "' + str(mini) + '") (options "") (descr "Trial"))'
    for line in lines[1:-1]+[local]:
        name, = re.findall(r'\(name "([^"]+)"\)', line)
        uri, = re.findall(r'\(uri "([^"]+)"\)', line)
        original = (source/uri.replace('${KIPRJMOD}/', '')).resolve(strict=True)
        check(ROOT in original.parents and '/' not in name, name)
        dest = out/'libraries'/(name + original.suffix)
        if is_fp:
            parts = {part for lib, part in footprints if lib == name}
            if not parts:
                continue
            dest.mkdir()
            for part in parts:
                check('/' not in part and '\\' not in part, part)
                shutil.copyfile(original/(part+'.kicad_mod'), dest/(part+'.kicad_mod'))
                used.add((name, part))
        else:
            shutil.copyfile(original, dest)
        result.append(line.replace(uri, '${KIPRJMOD}/libraries/'+dest.name))
    if is_fp:
        check(used == footprints, str(footprints-used))
    result.append(')')
    (out/table).write_text('\n'.join(result)+'\n')


def rewrite(raw, trial, mpns):
    output = []
    i = 0
    for block in blocks(raw):
        if not re.match(r'\(symbol\s', block):
            continue
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        if not ref or ref[1] not in trial:
            continue
        r = ref[1]
        start = raw.index(block, i)
        output.append(raw[i:start])
        i = start + len(block)
        props = {'Footprint': trial[r].GetFPIDAsString()}
        if r in mpns:
            props.update({'MPN': mpns[r], 'Manufacturer Part Number': mpns[r]})
        for field, value in props.items():
            pattern = r'(\(property\s+"' + field + r'"\s+)"(?:\\.|[^"\\])*"'
            block, n = re.subn(pattern, lambda m: m[1]+json.dumps(value, ensure_ascii=False), block)
            check(n == 1 or (n == 0 and field != 'Footprint'), r+' '+field)
        output.append(block)
    return ''.join(output)+raw[i:]


def prepare(path, board, trial, changes, items, pins):
    out = path.parent
    (out/'libraries').mkdir()
    footprints = {tuple(fp.GetFPIDAsString().split(':')) for fp in board.GetFootprints()}
    localized_table(out, CAD, footprints)
    localized_table(out, CAD.parent)
    mpns = {r:mpn for r, file, state, mpn in passive_choices(changes) if file}
    source = SCHEMATIC.stem
    root = SCHEMATIC.read_text().replace('(project "' + source + '"', '(project "' + path.stem + '"')
    root = root.replace('consolidated electrical draft', '40 mm package study - DRAFT')
    uuid = re.search(r'\(uuid ([0-9a-f-]+)\)', root)[1]
    path.write_text(root)
    (out/'sheets').mkdir()
    sheets = sorted((CAD.parent/'sheets').glob('*.kicad_sch'))
    check(len(sheets) == 30, 'Expected 30 child sheets')
    for sheet in sheets:
        raw = sheet.read_text()
        if sheet.stem == '07-four-esc':
            raw = apply(raw)
        raw = rewrite(raw, trial, mpns)
        raw = raw.replace('(project "' + source + '"', '(project "' + path.stem + '"')
        (out/'sheets'/sheet.name).write_text(raw)
    xml = out/'trial.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(xml),str(path)], check=True)
    check(read_xml(xml, items, {}) == pins, 'Schematic remap failed')
    data = ET.parse(xml)
    parts = {c.get('ref'):c for c in data.findall('components/comp')}
    check(parts.keys() == trial.keys() | {'IF1'}, 'Schematic population differs')
    # H1-H4 are purely mechanical NPTHs without schematic pins.
    for mount in MOUNTS:
        fp = board.FindFootprintByReference(mount)
        check(all(not p.GetNumber() and not p.GetNetname() for p in fp.Pads()), mount)
        fp.SetBoardOnly(True)
    for r, fp in trial.items():
        p = parts[r]
        check(p.findtext('footprint') == fp.GetFPIDAsString(), r+' footprint mismatch')
        check((p.find("property[@name='dnp']") is not None) == fp.IsDNP(), r+' DNP')
        check(p.findtext('value') == fp.GetValue(), r+' value mismatch')
        fp.SetExcludedFromBOM(p.find("property[@name='exclude_from_bom']") is not None)
        fp.GetField(k.FIELD_T_DATASHEET).SetText(p.findtext('datasheet') or '')
        stamp = '/'+uuid+p.find('sheetpath').get('tstamps')+p.findtext('tstamps').split()[0]
        fp.SetPath(k.KIID_PATH(stamp))
        fp.SetSheetname(p.find('sheetpath').get('names'))
        fp.SetSheetfile(p.find("property[@name='Sheetfile']").get('value'))
        for field in p.findall('fields/field'):
            name = field.get('name')
            if name in ('Footprint', 'Description', 'Datasheet'):
                continue
            fp.SetField(name, field.text or '')
            hidden = fp.GetField(name)
            hidden.SetVisible(False)
            hidden.SetLayer(k.B_Fab if fp.IsFlipped() else k.F_Fab)
            hidden.SetMirrored(fp.IsFlipped())
            hidden.SetPosition(fp.GetPosition())
