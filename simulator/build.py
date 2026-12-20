"""Generate an offline simulation page and index the exact project placement."""
from pathlib import Path
import csv
import math
import hashlib
import json
import sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'integrated'))
from sexpr_audit import parse, children, one
sys.path.insert(0, str(ROOT.parent / 'hardware'))
from route_rev_b0_hdi import catalog_stackup, profile


def public_placement():
    base = ROOT.parent
    def read(path):
        return (base / path).read_bytes().replace(b'\r\n', b'\n')
    pcb = base / 'hardware/rev-b0'
    raw = read(pcb/'DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb')
    source = read(pcb/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb')
    route = read('integrated/revb0/clock015/routing.json')
    report = json.loads(read('validation/b0-clock-route.json'))
    for key, data in [('board',raw), ('plan',route), ('base',source)]:
        if report[key + '_sha256'] != hashlib.sha256(data).hexdigest():
            raise ValueError('Stale clock study ' + key)
    obj = parse(raw.decode('utf-8'))
    plan = json.loads(route)
    def offset(node):
        return [round(float(v) - 120, 4) for v in node[1:3]]
    edges = [line for line in children(obj, 'gr_line') if one(line, 'layer')[1] == 'Edge.Cuts']
    outline = [offset(one(line, 'start')) for line in edges]
    if len(outline) != 8 or [offset(one(e, 'end')) for e in edges] != outline[1:]+outline[:1]:
        raise ValueError("Board outline changed")
    if (report['release'] is not False or report['vias'] or plan['vias'] or
            any(children(obj, tag) for tag in ('arc','via','zone'))):
        raise ValueError('Unexpected geometry or release state')
    nets = {n[1]:n[2] for n in children(obj,'net')}
    # Native single-pin no-connects have named declarations but cannot carry tracks.
    unused = {k for k,v in nets.items() if v.startswith('unconnected-')}
    if (nets.get('0') != '' or len(nets) != len(children(obj,'net')) or
            len(set(nets.values())) != len(nets) or len(nets)-1-len(unused) != report['named_nets'] or
            len(unused) != report['native_xml']['single_pin_no_connects'] or len(unused) != 97):
        raise ValueError('Net list changed')
    singleton_pads = []
    tracks, lengths, ends = [], {}, set()
    if len(plan['segments']) != 43 or len(children(obj,'segment')) != 43 or report['tracks'] != 43:
        raise ValueError('Unexpected clock segment count')
    for seg in children(obj,'segment'):
        net = nets[one(seg,'net')[1]]
        if one(seg,'net')[1] in unused:
            raise ValueError('Track on a no-connect pad')
        a,b = one(seg,'start'), one(seg,'end')
        width, layer = float(one(seg,'width')[1]), one(seg,'layer')[1]
        coords = [float(t) for pt in [a,b] for t in pt[1:3]]
        if [net,*coords,width,layer] != plan['segments'][len(tracks)] or layer != 'F.Cu' or width != 0.2:
            raise ValueError('Track differs from clock plan')
        tracks.append([net,layer,offset(a),offset(b),width])
        lengths[net] = lengths.get(net,0) + math.dist(coords[:2],coords[2:])
        ends.update((net,*offset(p)) for p in (a,b))
    if {n:round(v,5) for n,v in lengths.items()} != report['length_mm']:
        raise ValueError('Review revised route lengths')
    # Pad centres are markers. Their shapes and clearances remain in KiCad.
    anchors = {'U303.9':'DEC_SCLK', 'U1301.R15':'GND',
               'U1301.K3':'CAM_CLK_DISABLE', 'U1301.P13':'CAM_PCLK'}
    opens = {'U1301.K3':'PF5', 'U1301.P13':'PA6'}
    with (base/'integrated/revb0/13-ai-n657-pinmap.csv').open(newline='') as f:
        pins = {row['ball']:(row['physical_pin_name'],row['schematic_net']) for row in csv.DictReader(f)}
    for key, name in opens.items():
        if pins[key.split('.')[1]] != (name,anchors[key]):
            raise ValueError('Clock pin assignment changed')
    poses = {ref:[x,y,side,deg] for ref,x,y,side,deg in plan['locations']}
    if len(plan['locations']) != 4 or set(poses) != {'U304','C313','R308','R309'}:
        raise ValueError('Clock parts changed')
    holes, rows, pads = [], {}, {}
    for fp in children(obj, 'footprint'):
        at = one(fp,'at')
        centre = offset(at)
        if fp[1].startswith('MountingHole:'):
            holes.append(centre)
            continue
        fields = {a[1]:a[2] for a in children(fp, 'property')}
        ref = fields['Reference']
        if ref in rows:
            raise ValueError('Duplicate ' + ref)
        side = one(fp,'layer')[1][0]
        rows[ref] = [ref, fields['Value'], side, *centre,
                     len(set(p[1] for p in children(fp, 'pad') if p[1]))]
        angle = float(at[3]) if len(at)>3 else 0
        if ref in poses and poses[ref] != [float(at[1]),float(at[2]),side,angle]:
            raise ValueError('Clock pose changed')
        # KiCad uses clockwise image axes with positive board angles counterclockwise.
        co,si = math.cos(math.radians(angle)),math.sin(math.radians(angle))
        for pad in children(fp,'pad'):
            key = ref + '.' + pad[1]
            net = one(pad,'net')
            if net and net[1] in unused:
                if len(net) != 3 or net[2] != nets[net[1]]:
                    raise ValueError('No-connect identity changed')
                singleton_pads.append(net[1])
            if ref not in poses and key not in anchors:
                continue
            x,y = map(float,one(pad,'at')[1:3])
            pos = [round(centre[0]+co*x+si*y,4),round(centre[1]-si*x+co*y,4)]
            if (key in pads or side != 'F' or not net or len(net) != 3 or net[2] != nets[net[1]] or net[2] not in lengths or
                    net[2] != anchors.get(key,net[2]) or ((net[2],*pos) in ends) != (key not in opens)):
                raise ValueError('Review clock endpoint ' + key)
            pads[key] = [net[2],*pos]
    if sorted(singleton_pads) != sorted(unused):
        raise ValueError('No-connect pad missing or shared')
    if (len(rows),len(holes),report['all_on_board_symbols'],len(pads)) != (162,4,533,15):
        raise ValueError('Review the updated placement before packaging')
    if len(rows) != report['placed_electrical_footprints'] or sorted(rows) != sorted(
            item['reference'] for item in report['placed']):
        raise ValueError('Stale placement report')
    for item in report['placed']:
        row = rows[item['reference']]
        if row[1:5] != [item['value'],item['side'],
                        round(item['x_mm']-120,4), round(item['y_mm']-120,4)]:
            raise ValueError('Placement differs for ' + row[0])
    return dict(rows=sorted(rows.values()), outline=outline, holes=holes,
                tracks=tracks, lengths=report['length_mm'], pads=pads, opens=opens,
                total=report['all_on_board_symbols'],sha=report['board_sha256'])


def hdi_view(parent):
    """Index the study only if its parent, escapes and selected endpoints agree."""
    base = ROOT.parent
    board = base / 'hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION'
    plans = base / 'integrated/revb0/hdi016'
    report = json.loads((base / 'validation/b0-hdi-escape.json').read_bytes())
    paths = dict(board=board.with_suffix('.kicad_pcb'), project=board.with_suffix('.kicad_pro'),
                 rules=board.with_suffix('.kicad_dru'), plan=plans/'escape.json',
                 profile=plans/'process.json', base=board.with_name('DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb'))
    files = {k:p.read_bytes().replace(b'\r\n', b'\n') for k,p in paths.items()}
    for key, raw in files.items():
        if hashlib.sha256(raw).hexdigest() != report[key + '_sha256']:
            raise ValueError('Stale HDI study ' + key)
    if parent['sha'] != report['base_sha256'] or len(parent['rows']) != report['placed_electrical_footprints']:
        raise ValueError('Wrong HDI parent')
    if any(report[k] is not False for k in ('release','stack_verified','reference_plane_verified','physical_tests')):
        raise ValueError('Review HDI study status')
    obj, original = [parse(files[k].decode('utf-8')) for k in ('board','base')]
    process = json.loads(files['profile'])
    profile(process)
    setup, = children(obj, 'setup')
    parent_setup, = children(original, 'setup')
    expected_stack = parse(catalog_stackup(process))
    if (children(setup, 'stackup') != [expected_stack] or
            [field for field in setup if field != expected_stack] != parent_setup):
        raise ValueError('Review HDI board setup and catalog stack')
    if (any(children(obj,k) != children(original,k) for k in ('footprint','net','layers','gr_line'))
            or any(children(obj,k) for k in ('arc','zone'))):
        raise ValueError('Review changed HDI board geometry')
    plan = json.loads(files['plan'])
    def offset(x,y):
        return [round(x-120,4),round(y-120,4)]
    def display(row):
        net,x,y,a,b,width,layer = row
        return [net,layer,offset(x,y),offset(a,b),width]
    # Replace only R308's two leads with three segments at the relocated return via.
    expected = parent['tracks'].copy()
    net = 'CAM_CLK_DISABLE'
    i = expected.index(display([net,118.4,114.99,118.1,114.99,0.2,'F.Cu']))
    if expected[i+1] != display([net,118.1,114.99,117.68,115.41,0.2,'F.Cu']):
        raise ValueError('Review parent R308 leads')
    expected[i:i+2] = [display([net,118.4,114.99,117.715,114.99,0.2,'F.Cu']),
                       display([net,117.715,114.99,117.715,115.375,0.2,'F.Cu']),
                       display([net,117.715,115.375,117.68,115.41,0.2,'F.Cu'])]
    nets = {n[1]:n[2] for n in children(obj,'net')}
    tracks, vias, lengths, graph = [], [], {}, {}
    def join(a,b):
        graph.setdefault(a,set()).add(b)
        graph.setdefault(b,set()).add(a)
    layers = {'F.Cu':0,'In1.Cu':0}
    additions = []
    for seg in children(obj,'segment'):
        net,layer = nets[one(seg,'net')[1]],one(seg,'layer')[1]
        coords = [float(v) for end in ('start','end') for v in one(seg,end)[1:3]]
        row = [net,*coords,float(one(seg,'width')[1]),layer]
        if len(tracks) >= len(expected):
            additions.append(row)
        tracks.append(display(row))
        layers[layer] += 1
        lengths[net] = lengths.get(net,0) + math.dist(coords[:2],coords[2:])
        join((net,layer,*coords[:2]),(net,layer,*coords[2:]))
    if (tracks[:len(expected)] != expected or additions != plan['segments'] or
            len(tracks) != 53 or report['tracks'] != 53 or layers != report['layer_tracks'] or
            layers != {'F.Cu':48,'In1.Cu':5}):
        raise ValueError('HDI segments differ from plan')
    span = ['F.Cu','In1.Cu']
    for via in children(obj,'via'):
        net = nets[one(via,'net')[1]]
        x,y = map(float,one(via,'at')[1:3])
        size,drill = (float(one(via,k)[1]) for k in ('size','drill'))
        ports = [(net,layer,x,y) for layer in span]
        if (via[1] != 'micro' or one(via,'layers')[1:] != span or
                [size,drill] != [0.3,0.1] or not all(p in graph for p in ports)):
            raise ValueError('Invalid HDI via or landing')
        join(*ports)
        vias.append([net,x,y,size,drill])
    if vias != plan['vias'] or len(vias) != 4 or report['vias'] != 4 or report['laser_span'] != span:
        raise ValueError('HDI vias differ from plan')
    for pad in parent['opens']:
        net,x,y = parent['pads'][pad]
        pending, seen = [(net,'F.Cu',round(x+120,4),round(y+120,4))], set()
        while pending:
            node = pending.pop()
            seen.add(node)
            pending.extend(graph.get(node,set()) - seen)
        if seen != {node for node in graph if node[0] == net}:
            raise ValueError('Missing HDI path to ' + pad)
    if {n:round(v,6) for n,v in lengths.items()} != report['length_mm']:
        raise ValueError('HDI length mismatch')
    return dict(tracks=tracks, vias=[[n,*offset(x,y),d,h] for n,x,y,d,h in vias],
                lengths=report['length_mm'], sha=report['board_sha256'])


def build(target):
    files = ['core/receiver.js', 'core/vision.js', 'core/flight.js', 'scene/renderer.js',
             'scene/buildings.js', 'scene/street.js', 'scene/actors.js',
             'scene/world.js', 'sdk/policy.js', 'studio/app.js']
    def read(name):
        return (ROOT/name).read_text(encoding='utf-8')
    scripts = '\n'.join('<script>'+read(f)+'</script>' for f in files)
    page = read('studio/index.html').replace('/*STYLE*/',read('studio/style.css'))
    placement = public_placement()
    placement["hdi"] = hdi_view(placement)
    index = json.dumps(placement,separators=(',',':')).replace('<',r'\u003c')
    page = page.replace('<!--BUNDLE-->',scripts).replace('/*PLACEMENT*/null',index)
    notice = read('../LICENSE').strip()
    if not notice.startswith('MIT License') or '--' in notice:
        raise ValueError('Review changed project licence before packaging')
    page += '\n<!--\n' + notice + '\n-->\n'
    target.write_bytes(page.encode('utf8'))
    print(hashlib.sha256(target.read_bytes()).hexdigest(),target)


if __name__ == '__main__':
    if len(sys.argv)>2:
        sys.exit('Usage: python3 simulator/build.py [output.html]')
    build(Path(sys.argv[1] if len(sys.argv)>1 else 'Nuron-Studio.html'))
