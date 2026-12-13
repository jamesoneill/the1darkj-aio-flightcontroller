"""Generate an offline simulation page and index the exact project placement."""
from pathlib import Path
import hashlib
import json
import sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'integrated'))
from sexpr_audit import parse, children, one


def public_placement():
    # The drawing and the report use the same board origin. Review a changed
    # outline or routed PCB before describing any new study as the baseline.
    pcb = ROOT.parent / 'hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb'
    raw = pcb.read_bytes().replace(b'\r\n', b'\n')
    obj = parse(raw.decode('utf-8'))
    report = json.loads((ROOT.parent / 'validation/b0-placement-study.json').read_bytes())
    def offset(node):
        return [round(float(v) - 120, 4) for v in node[1:3]]
    edges = [line for line in children(obj, 'gr_line') if one(line, 'layer')[1] == 'Edge.Cuts']
    outline = [offset(one(line, 'start')) for line in edges]
    if len(outline) != 8 or [offset(one(e, 'end')) for e in edges] != outline[1:]+outline[:1]:
        raise ValueError("Board outline changed")
    holes, rows = [], {}
    for fp in children(obj, 'footprint'):
        centre = offset(one(fp, 'at'))
        if fp[1].startswith('MountingHole:'):
            holes.append(centre)
            continue
        fields = {a[1]:a[2] for a in children(fp, 'property')}
        ref = fields['Reference']
        if ref in rows:
            raise ValueError('Duplicate ' + ref)
        rows[ref] = [ref, fields['Value'], one(fp, 'layer')[1][0], *centre,
                     len(set(p[1] for p in children(fp, 'pad') if p[1]))]
    if (len(rows),len(holes),report['all_on_board_symbols']) != (158,4,533) or any(
            children(obj, tag) for tag in ('segment','arc','via','zone')):
        raise ValueError('Review the updated placement before packaging')
    if sorted(rows) != sorted(item['reference'] for item in report['placed']):
        raise ValueError('Stale placement report')
    for item in report['placed']:
        row = rows[item['reference']]
        if row[1:5] != [item['value'],item['side'],
                        round(item['x_mm']-120,4), round(item['y_mm']-120,4)]:
            raise ValueError('Placement differs for ' + row[0])
    return dict(rows=sorted(rows.values()), outline=outline, holes=holes,
                total=report['all_on_board_symbols'],sha=hashlib.sha256(raw).hexdigest())


def build(target):
    files = ['core/receiver.js', 'core/flight.js', 'scene/renderer.js',
             'scene/buildings.js', 'scene/street.js', 'scene/actors.js',
             'scene/world.js', 'sdk/policy.js', 'studio/app.js']
    def read(name):
        return (ROOT/name).read_text(encoding='utf-8')
    scripts = '\n'.join('<script>'+read(f)+'</script>' for f in files)
    page = read('studio/index.html').replace('/*STYLE*/',read('studio/style.css'))
    index = json.dumps(public_placement(),separators=(',',':')).replace('<',r'\u003c')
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
