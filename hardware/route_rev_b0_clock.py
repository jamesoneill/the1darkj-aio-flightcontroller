#!/usr/bin/env python3
"""Issue 15. Deterministic clock routes on the 40 mm pre-route placement.

Rebuild the historical placement first. Do not use either study for export.
All coordinates, widths and diameters in the separate input are millimetres.
"""
from hashlib import sha256
from pathlib import Path
from collections import Counter, defaultdict
import json
import math
import re
import runpy
import tempfile
import subprocess
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / 'hardware/rev-b0'
PLAN = ROOT / 'integrated/revb0/clock015/routing.json'
PCB = CAD / 'DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb'
REPORT = ROOT / 'validation/b0-clock-route.json'
ALLOWED = {'GND','3V3_AI_MAIN','CAM_PCLK','DEC_SCLK','CAM_CLK_DISABLE'}
FAB_REFS = ('C1303','C1322','C1324','R1602','C313','R308','R309')
PADS = {
    'U304': {'1': 'CAM_CLK_DISABLE','2': 'DEC_SCLK','3': 'GND','4': 'CAM_PCLK','5': '3V3_AI_MAIN'},
    'C313': {'1': '3V3_AI_MAIN','2': 'GND'},
    'R308': {'1': 'CAM_CLK_DISABLE','2': '3V3_AI_MAIN'},
    'R309': {'1': 'CAM_PCLK','2': 'GND'},
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def move_references(board):
    """Preserve local reference fields on the assembly drawing, away from exposed pads."""
    for ref in FAB_REFS:
        pattern = (r'(\(property "Reference" "' + ref +
                   r'"\s*\(at [^)]*\)\s*\(layer )"F.SilkS"')
        board, count = re.subn(pattern, r'\1"F.Fab"', board)
        require(count == 1, 'Check reference placement '+ref)
    return board


def check_paths(plan):
    """Each reviewed local path is a single unbranched chain on the front."""
    require(set(plan) == {'locations', 'segments', 'vias'} and plan['vias'] == [],
            'Review new layers and copper objects separately')
    require(len(plan['segments']) == 43, 'Review changed route count')
    graphs = {net: defaultdict(set) for net in ALLOWED}
    for net,x,y,a,b,width,layer in plan['segments']:
        require(net in ALLOWED and layer == 'F.Cu' and width == 0.20,
                'Unexpected track net, layer or width')
        graph = graphs[net]
        require((a,b) not in graph[x,y], 'Duplicated segment')
        graph[x,y].add((a,b))
        graph[a,b].add((x,y))
    for net,graph in graphs.items():
        ends = [v for v,edges in graph.items() if len(edges)==1]
        require(len(ends)==2 and all(len(e)<=2 for e in graph.values()), 'Broken path '+net)
        visited = set()
        todo = [ends[0]]
        while todo:
            v = todo.pop()
            visited.add(v)
            todo.extend(graph[v]-visited)
        require(len(visited)==len(graph), 'Detached loop '+net)


def local_paths(g):
    """Bind hierarchical names to the actual case of each assembled child sheet."""
    parse, one, children = (g[k] for k in ('parse','one','children'))
    root = parse((CAD/'the1darkj-whoop-aio.kicad_sch').read_text())
    names = {}
    for sheet in children(root, 'sheet'):
        props = g['props'](sheet)
        names[Path(props['Sheetfile']).stem] = props['Sheetname']
    mapping = {}
    for name in g['netids']:
        if not name.startswith('/'):
            continue
        _, stem, label = name.split('/')
        actual = names[stem]
        require(actual.casefold()==stem.casefold() and actual!=stem,'Check sheet path '+name)
        mapping[name] = '/'+actual+'/'+label
    require(len(mapping)==17 and len(set(mapping.values()))==17, 'Unexpected local net count')
    require(not (set(mapping.values()) & set(g['netids'])), 'Local net collision')
    return mapping


def envelope(g, ref, x, y, angle):
    a,b,c,d = g['courtyard_bbox'](ref)
    corners = [(a,b),(c,d),(a,d),(c,b)]
    for _ in range((angle//90)%4):
        corners = [(v,-u) for u,v in corners]
    return (x+min(u for u,v in corners),y+min(v for u,v in corners),
            x+max(u for u,v in corners),y+max(v for u,v in corners))


def project_schematic(g, board, xml):
    """Reconcile populated pads and fields against native, explicitly marked singletons."""
    parse, blocks, one, props, uid, q = (g[k] for k in ('parse','blocks','one','props','U','Q'))
    parts = {part.get('ref'):part for part in xml.findall('./components/comp')}
    pins, unused = {}, {}
    for net in xml.findall('./nets/net'):
        name = net.get('name')
        nodes = net.findall('node')
        for node in nodes:
            pin = node.get('ref'),node.get('pin')
            require(pin not in pins,'Duplicate XML pin '+str(pin))
            pins[pin] = name
            if name.startswith('unconnected-'):
                require(len(nodes)==1 and 'no_connect' in node.get('pintype','').split('+'),
                        'Missing native no-connect marker '+name)
                # KiCad XML unescapes the slash within JTDO/TRACESWO on M15.
                # Board net identifiers must distinguish it from a sheet separator.
                if '/' in name:
                    require(pin == ('U1301','M15') and name.count('/') == 1 and
                            'JTDO/TRACESWO' in name, 'Review new identifier encoding')
                    name = name.replace('/', '{slash}')
                unused[pin] = name
    require(len(pins)==1695 and len(parts)==534, 'Review schematic population')
    ids = {}
    counts = Counter()
    checked = Counter()
    for fp in list(blocks(board)):
        if not fp.startswith('(footprint '):
            continue
        tree = parse(fp)
        fields = props(tree)
        ref = fields.get('Reference')
        if ref not in g['rows']:
            continue
        part = parts[ref]
        side = one(tree,'layer')[1][0]
        require(part.findtext('value')==fields['Value'] and
                part.findtext('footprint')==tree[1], 'Wrong PCB part '+ref)
        edited = fp
        for raw in blocks(fp):
            if not raw.startswith('(pad '):
                continue
            pad = parse(raw)
            pin = (ref,pad[1])
            net = one(pad,'net')
            if not pin[1]:
                require(net is None, 'Anonymous pad has a net '+ref)
                continue

            checked[pin] += 1
            if net:
                require(net[2]==pins[pin] and pin not in unused, 'Net mismatch '+str(pin))
                continue
            require(pin in unused, 'Missing signal '+str(pin))
            name = unused[pin]
            require(name not in ids, 'Shared unconnected net '+name)
            ids[name] = max(g['netids'].values()) + 1 + len(ids)
            new = raw[:-1]+f' (net {ids[name]} {q(name)}))'
            edited = edited.replace(raw,new,1)
        for field in part.findall('fields/field'):
            key, value = field.get('name'), field.text or ''
            if key == 'Footprint' or (not value and key in ('Datasheet','Description')) or fields.get(key) == value:
                continue
            if key in fields:
                anchor = f'(property {q(key)} ""'
                require(not fields[key] and edited.count(anchor)==1, 'Conflicting field '+ref+' '+key)
                edited = edited.replace(anchor, f'(property {q(key)} {q(value)}')
            else:
                mirror = ' (justify mirror)' if side=='B' else ''
                edited = (edited[:-1] + f'\n(property {q(key)} {q(value)} (at 0 0 0) (layer "{side}.Fab") '
                          f'(hide yes) (uuid {uid(ref+"/field/"+key)}) (effects '
                          f'(font (size 0.5 0.5) (thickness 0.1)){mirror})))')
            counts[key] += 1
        board = board.replace(fp,edited,1)
    require({key:n for key,n in checked.items() if n>1}=={("U504","1"):2}, "Check multi-land pins")
    require(sum(checked.values())==676 and len(ids)==96, 'Unexpected numbered or no-connect pads')
    k = board.index('(net 0 "")') + len('(net 0 "")')
    board = board[:k]+''.join(f'\n(net {i} {q(n)})' for n,i in ids.items())+board[k:]
    return board, {'numbered_pads':sum(checked.values()), 'single_pin_no_connects':len(ids),
                   'fields_copied':dict(sorted(counts.items()))}


def export_schematic():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'net.xml'
        subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(path),
                        str(CAD/'the1darkj-whoop-aio.kicad_sch')],check=True)
        return ET.parse(path)


def render(g, plan):
    check_paths(plan)
    parse, one, children, uid, quote = (g[k] for k in ('parse','one','children','U','Q'))
    base = g['board']
    require(len(g['summary'])==158 and not g['skipped'], 'Review changed base population')
    require(len(plan['locations'])==len(PADS) and
            {r[0] for r in plan['locations']}==set(PADS),'Unexpected clock population')
    mapping = local_paths(g)
    for old,new in mapping.items():
        base = base.replace(quote(old),quote(new))
    base = base.replace('40mm partial placement study','40mm partial clock routing study')
    base = base.replace('PARTIAL PLACEMENT / NO ROUTED COPPER','PARTIAL CLOCK ROUTING')
    base = base.replace('PARTIAL / UNROUTED - NOT FOR FAB','CLOCK STUDY - NOT FOR FAB')
    base = base.replace('(date "2026-12-05")','(date "2026-12-13")')
    out = [base.rstrip()[:-1]]
    placements = g['summary'].copy()
    occupied = {r:g['courtyard_rect'](r,*pos) for r,pos in g['loc'].items() if pos[2]=='F'}
    nets = g['netids']
    for ref,x,y,side,angle in plan['locations']:
        require(side=='F' and ref not in g['loc'] and angle in (0,90,-90,180),ref)
        rect = envelope(g,ref,x,y,angle)
        require(g['inside'](rect) and all(g['disjoint'](rect,m) for m in g['mounts']),ref+' edge or hole')
        for neighbour,bounds in occupied.items():
            require(g['disjoint'](rect,bounds),ref+' courtyard near '+neighbour)
        occupied[ref] = rect
        row = g['rows'][ref]
        require(row['fitted_per_board']=='1' and row['sheet']=='05-camera-tap.kicad_sch',ref+' inactive')
        ns, errors, path = g['infos'][row['sheet']][ref]
        require(not errors and ns==PADS[ref],ref+' pin mapping')
        raw = (ROOT/row['footprint_path']).read_text()
        pads = [p[1] for p in children(parse(raw),'pad')]
        require(sorted(pads)==sorted(ns),ref+' pad mismatch')
        block, summary = g['embedded_part'](ref,row,x,y,side,raw,ns,path,angle)
        out.append(block)
        placements.append(summary)
    length = Counter()
    for net,x1,y1,x2,y2,width,layer in plan['segments']:
        require(all(100 < n < 140 for n in (x1,y1,x2,y2)), 'Out of bounds')
        dx,dy = abs(x2-x1),abs(y2-y1)
        require(dx+dy>0 and (not dx or not dy or abs(dx-dy)<1e-6), 'Invalid segment')
        key = (net,layer,*sorted(((x1,y1),(x2,y2))))
        length[net] += math.hypot(dx,dy)
        out.append(f'(segment (start {x1} {y1}) (end {x2} {y2}) (width {width}) '
                   f'(layer "{layer}") (net {nets[net]}) (uuid {uid("clock/"+str(key))}))')
    board = move_references('\n'.join(out)+'\n)\n')
    board, native = project_schematic(g, board, export_schematic())
    doc = parse(board)
    require(len(children(doc,'footprint'))==len(placements)+4,'Missing outline hardware')
    report = {
        'status':'PARTIAL CLOCK STUDY / DO NOT FABRICATE',
        'base_sha256':sha256(g['board'].encode()).hexdigest(),
        'plan_sha256':sha256(PLAN.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        'board_sha256':sha256(board.encode()).hexdigest(),
        'placed_electrical_footprints':len(placements),
        'all_on_board_symbols':g['report']['all_on_board_symbols'],
        'named_nets':len(nets), 'tracks':len(children(doc,'segment')), 'vias':len(children(doc,'via')),
        'local_path_changes':mapping, 'length_mm':{k:round(v,5) for k,v in sorted(length.items())},
        'native_xml':native, 'references_moved_to_fab':list(FAB_REFS), 'release':False,'placed':placements,
    }
    return board,report


def main():
    if not __debug__:
        raise SystemExit('Run without Python optimisation so placement assertions execute')
    g = runpy.run_path(str(ROOT/'hardware/place_rev_b0_study.py'))
    board, report = render(g,json.loads(PLAN.read_text()))
    PCB.write_bytes(board.encode())
    REPORT.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('Clock study',report['board_sha256'], report['tracks'],'segments', report['vias'],'vias')


if __name__=='__main__':
    main()
