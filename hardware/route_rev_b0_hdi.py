#!/usr/bin/env python3
"""Deterministic private HDI extension of the issue 15 study. No release outputs."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'integrated'))
from sexpr_audit import parse, children, one

CAD = ROOT/'hardware/rev-b0'
BASE = CAD/'DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb'
INPUT = ROOT/'integrated/revb0/hdi016'
PREFIX = CAD/'DRAFT-hdi-escape-NOT-FOR-FABRICATION'
BOARD = PREFIX.with_suffix('.kicad_pcb')
PROJECT = PREFIX.with_suffix('.kicad_pro')
RULES = PREFIX.with_suffix('.kicad_dru')
REPORT = ROOT/'validation/b0-hdi-escape.json'
PARENT = '368e517ccbc83ada61d625d238bb7e30d8dad7e61683cc524810ebe6e5ca3af3'
CLK, OE = 'CAM_PCLK','CAM_CLK_DISABLE'
SPAN = ['F.Cu','In1.Cu']


def need(value, reason):
    if not value:
        raise ValueError(reason)


def digest(text):
    return sha256(text.encode()).hexdigest()


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/hdi016/'+name))


def pretty(obj):
    return json.dumps(obj,indent=2)+'\n'


def profile(p):
    need(p['fabrication_approved'] is False and p['pressed_stack_confirmed'] is False,
         'Unapproved construction')
    need(p['layer_order'] == ['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
         and p['laser_span'] == SPAN and p['finished_target']==0.8 and
         p['reference_layer_target']=='In2.Cu', 'Layer or board target')
    need(p['units']=='mm' and p['finish_candidate']=='ENIG' and
         p['material_candidate']=='S1000-2M' and p['outer_prepreg_candidate']=='1078 RC69' and
         p['laser_fill']=='copper, planarised' and
         p['via_in_pad'] is False and p['via_stacking'] is False, 'Unreviewed plating')
    stack = p['catalog_stack']
    need(stack['name']=='JLCH06081HN1-1078' and
         stack['catalog_id']=='b43ae2a39d8a42409ab03f8a712aabd0' and
         stack['finished_mm']==0.79 and stack['finished_tolerance_mm']==0.10 and
         stack['via_spans']==[[1,2,1],[1,6,0],[5,6,1]],
         'Review supplier HDI template and via spans')
    layers = stack['layers']
    need([r['type'] for r in layers[1::2]]==['prepreg','core','prepreg','core','prepreg'] and
         all(r['type']=='copper' for r in layers[::2]), 'Review HDI layer order')
    need([r['mm'] for r in layers[::2]]==[0.035,0.0152,0.0152,0.0152,0.0152,0.035]
         and [r['mm'] for r in layers[1::2]]==[0.0784,0.15,0.2008,0.15,0.0784],
         'Review copper and dielectric thicknesses')
    dielectrics = layers[1::2]
    need([r['before_adjustment_mm'] for r in dielectrics]==[0.086,0.15,0.216,0.15,0.086] and
         [r['dk'] for r in dielectrics]==[3.99,4.35,4.46,4.35,3.99] and
         [r['material'] for r in dielectrics]==['1078RC69%3.39mil','S1000-2M',
                                               '7628RC50%8.5mil','S1000-2M','1078RC69%3.39mil'],
         'Review material parameters against supplier catalog')
    laser = p['laser_diameter']
    need(0.05 <= p['outer_dielectric_nominal'] == 0.086 < laser == 0.1 and
         p['via_land']==0.3 and p['min_annular_ring']==0.1 and
         round(p['via_land']-laser,6)>=2*p['min_annular_ring'], 'Laser geometry')
    need(p['minimum_hole_to_copper']==p['minimum_hole_to_hole']==0.25 and
         p['default_track']==p['default_clearance']==0.2 and p['p13_neck_width']==0.12 and
         p['p13_neck_to_neighbour']==0.16 and p['via_spacing_local']==0.20, 'Unexpected rule change')
    limits = dict(min_track_width=p['default_track'], min_hole_clearance=p['minimum_hole_to_copper'],
                  min_hole_to_hole=p['minimum_hole_to_hole'], min_copper_edge_clearance=0.5,
                  min_microvia_diameter=p['via_land'], min_microvia_drill=laser,
                  min_via_annular_width=p['min_annular_ring'], min_via_diameter=0.5,
                  min_through_hole_diameter=0.3, allow_microvias=True)
    default = dict(name='Default',clearance=p['default_clearance'],track_width=p['default_track'],
                   via_diameter=0.5,via_drill=0.3,microvia_diameter=p['via_land'],microvia_drill=laser)
    return pretty(dict(meta=dict(filename=PROJECT.name,version=1),
                       board=dict(design_settings=dict(rules=limits,drc_exclusions=[])),
                       net_settings=dict(classes=[default],meta=dict(version=3))))


def catalog_stackup(p):
    """Represent the catalog cross-section. Mask thickness and laminate loss are unspecified."""
    stack = p['catalog_stack']
    lines = ['(stackup', '(layer "F.SilkS" (type "Top Silk Screen") (color "White"))',
             '(layer "F.Paste" (type "Top Solder Paste"))',
             '(layer "F.Mask" (type "Top Solder Mask") (color "Black"))']
    for index, spec in enumerate(stack['layers']):
        kind, thickness = spec['type'], spec['mm']
        if kind == 'copper':
            layer = p['layer_order'][index // 2]
            lines.append(f'(layer "{layer}" (type "copper") (thickness {thickness}))')
        else:
            material = p['material_candidate']
            if kind == 'prepreg':
                material += ' ' + spec['material']
            lines.append(f'(layer "dielectric {1 + index // 2}" (type "{kind}") '
                         f'(thickness {thickness}) (material "{material}") (epsilon_r {spec["dk"]}))')
    lines.extend(['(layer "B.Mask" (type "Bottom Solder Mask") (color "Black"))',
                  '(layer "B.Paste" (type "Bottom Solder Paste"))',
                  '(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))',
                  f'(copper_finish "{p["finish_candidate"]}"))'])
    return '\n'.join(lines)


def design_rules():
    # Only the identified copper pairs qualify. Keep all other nets at 0.20 mm.
    lead = ("A.Type == 'Track' && A.NetName == 'CAM_PCLK' && A.Start_X == 115.75mm "
            "&& A.Start_Y == 121mm && A.End_X == 115.25mm && A.End_Y == 120.5mm")
    return f"""(version 1)
(rule "P13 to vacant N12"
    (layer "F.Cu")
    (condition "{lead}")
    (constraint track_width (min 0.12mm) (max 0.12mm)))
(rule "P13 lead past N13 and P12"
    (layer "F.Cu")
    (condition "{lead} && B.Type == 'Pad' && B.memberOfFootprint('U1301') && (B.Pad_Number == 'P12' || B.Pad_Number == 'N13')")
    (constraint clearance (min 0.16mm)))
"""


def check_plan(plan, p):
    need(set(plan)=={'vias','segments'} and len(plan['vias'])==4 and len(plan['segments'])==9,'Copper counts')
    ends = {CLK:((115.75,121.0),(120.265,122.38)),OE:((110.75,119.0),(117.715,114.99))}
    need(Counter(seg[0] for seg in plan['segments'])=={CLK:5,OE:4} and
         Counter(via[0] for via in plan['vias'])=={CLK:2,OE:2}, 'Unexpected HDI net')
    via_pts = {CLK:[(115.25,120.50),(119.48,122.53)],OE:[(110.75,119.75),(117.715,114.99)]}
    for net in ends:
        vs = [v for v in plan['vias'] if v[0]==net]
        need(vs==[[net,*pt,p['via_land'],p['laser_diameter']] for pt in via_pts[net]],'Laser location/size')
        pieces = [s for s in plan['segments'] if s[0]==net]
        seq = [ends[net][0],via_pts[net][0]]
        if net==CLK:
            seq.extend([(117.28,122.53),via_pts[net][1],(119.63,122.38),ends[net][1]])
        else:
            seq += [(111.75,119.75),(116.51,114.99),ends[net][1]]
        need(len(pieces)==len(seq)-1,'Broken route')
        for j,(a,b) in enumerate(zip(seq,seq[1:])):
            w = p['p13_neck_width'] if net==CLK and j==0 else p['default_track']
            layer='F.Cu' if j==0 or (net==CLK and j>=3) else 'In1.Cu'
            need(pieces[j]==[net,*a,*b,w,layer], 'Unreviewed geometry '+net)


def build():
    source = BASE.read_text()
    need(digest(source)==PARENT,'Regenerate and review the issue 15 parent first')
    config=(INPUT/'process.json').read_text()
    coords=(INPUT/'escape.json').read_text()
    p,plan=json.loads(config),json.loads(coords)
    project=profile(p)
    rules=design_rules()
    check_plan(plan,p)
    doc=parse(source)
    ids={v[2]:int(v[1]) for v in children(doc,'net')}
    need(not children(doc,'via') and not children(doc,'zone') and len(children(doc,'segment'))==43,'Base copper')
    base=source.replace('40mm partial clock routing study','40mm HDI escape study')
    base=base.replace('PARTIAL CLOCK ROUTING','HDI ESCAPE ONLY').replace('CLOCK STUDY - NOT FOR FAB','HDI STUDY - NOT FOR FAB')
    setup = '(setup (pad_to_mask_clearance 0))'
    need(base.count(setup)==1, 'Review existing stack-up before assigning the HDI catalog')
    base = base.replace(setup, '(setup ' + catalog_stackup(p) + ' (pad_to_mask_clearance 0))')
    # Replace only the two R308 lead segments. Keep the laser and L2 route
    # clear of the projection of the switching pad on the rear side.
    def seg(net,x,y,a,b,w,layer,key):
        return (f'(segment (start {x} {y}) (end {a} {b}) (width {w}) (layer "{layer}") '
                f'(net {ids[net]}) (uuid {uid(key)}))')
    mid = next(s for s in source.splitlines() if s.startswith('(segment (start 118.1 114.99) (end 117.68 115.41)'))
    start = next(s for s in source.splitlines() if s.startswith('(segment (start 118.4 114.99) (end 118.1 114.99)'))
    parts=[seg(OE,118.4,114.99,117.715,114.99,0.2,'F.Cu','tap-a'),
           seg(OE,117.715,114.99,117.715,115.375,0.2,'F.Cu','tap-v'),
           seg(OE,117.715,115.375,117.68,115.41,0.2,'F.Cu','tap-b')]
    lines=[base.replace(start+'\n'+mid,'\n'.join(parts)).rstrip()[:-1].rstrip()]
    for j,piece in enumerate(plan['segments']):
        lines.append(seg(*piece,'track-'+str(j)))
    for j,(net,x,y,d,h) in enumerate(plan['vias']):
        lines.append(f'(via micro (at {x} {y}) (size {d}) (drill {h}) (layers "F.Cu" "In1.Cu") '
                     f'(net {ids[net]}) (uuid {uid("via-"+str(j))}))')
    board='\n'.join(lines+[')',''])
    tree=parse(board)
    lengths=Counter()
    count=Counter()
    nets={str(v):k for k,v in ids.items()}
    for s in children(tree,'segment'):
        net=nets[one(s,'net')[1]]
        lengths[net]+=math.dist(*[tuple(map(float,one(s,k)[1:])) for k in ('start','end')])
        count[one(s,'layer')[1]]+=1
    need(sum(count.values())==53 and len(children(tree,'via'))==4,'Study copper')
    report=dict(status='HDI STUDY / DO NOT FABRICATE',release=False,base_sha256=PARENT,
                board_sha256=digest(board),plan_sha256=digest(coords),profile_sha256=digest(config),
                project_sha256=digest(project),rules_sha256=digest(rules),tracks=53,vias=4,
                layer_tracks=dict(count),length_mm={k:round(v,6) for k,v in sorted(lengths.items())},
                laser_span=SPAN,placed_electrical_footprints=len(children(tree,'footprint'))-4,
                reference_plane_verified=False,stack_verified=False,physical_tests=False)
    return {BOARD:board,PROJECT:project,RULES:rules,REPORT:pretty(report)}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    for path,body in build().items():
        if args.check:
            need(path.read_text()==body,'Stale file '+str(path))
        else:
            path.write_bytes(body.encode())
        print(digest(body),path.name)


if __name__=='__main__':
    main()
