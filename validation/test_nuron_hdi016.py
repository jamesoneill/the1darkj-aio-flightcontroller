"""Coverage for the reversible issue 16 HDI derivative. Includes no physical claims."""
from copy import deepcopy
from pathlib import Path
from collections import Counter
import json
import runpy
import unittest

ROOT=Path(__file__).resolve().parents[1]
g=runpy.run_path(str(ROOT/'hardware/route_rev_b0_hdi.py'))
from sexpr_audit import parse, children, one


class HDI(unittest.TestCase):
    def setUp(self):
        self.process=json.loads((g['INPUT']/'process.json').read_text())
        self.plan=json.loads((g['INPUT']/'escape.json').read_text())

    def test_sources_rebuild_exactly(self):
        for path,body in g['build']().items():
            self.assertEqual(body,path.read_text(),str(path))
        self.assertEqual(g['PARENT'],g['digest'](g['BASE'].read_text()))

    def test_process_rejects_unqualified_changes(self):
        for key,bad in [('fabrication_approved',True),('pressed_stack_confirmed',True),
                        ('laser_span',['F.Cu','In2.Cu']), ('finished_target',1.0),
                        ('outer_dielectric_nominal',0.1),('via_land',0.25),('laser_diameter',0.09),
                        ('via_in_pad',True),('via_stacking',True),('default_track',0.12),
                        ('default_clearance',0.16),('minimum_hole_to_copper',0.15),
                        ('via_spacing_local',0.15),('p13_neck_width',0.11),
                        ('p13_neck_to_neighbour',0.15),('laser_fill','open'),
                        ('finish_candidate','HASL')]:
            with self.subTest(field=key),self.assertRaises(ValueError):
                g['profile']({**self.process,key:bad})

    def test_catalog_stackup(self):
        board=parse(g['BOARD'].read_text())
        setup=one(board,'setup')
        stack=one(setup,'stackup')
        self.assertEqual([row for row in setup if row!=stack],one(parse(g['BASE'].read_text()),'setup'))
        physical=[r for r in children(stack,'layer') if one(r,'type')[1] in ('core','copper','prepreg')]
        self.assertEqual([r[1] for r in physical[::2]],self.process['layer_order'])
        self.assertEqual([float(one(r,'thickness')[1]) for r in physical],
                         [0.035,0.0784,0.0152,0.15,0.0152,0.2008,0.0152,0.15,0.0152,0.0784,0.035])
        self.assertEqual([float(one(r,'epsilon_r')[1]) for r in physical[1::2]],
                         [3.99,4.35,4.46,4.35,3.99])
        self.assertEqual(one(stack,'copper_finish')[1],'ENIG')
        for field, bad in [('name','rigid'),('via_spans',[[1,6,0]]),('finished_mm',1.6),
                           ('finished_tolerance_mm',0.01)]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                process=deepcopy(self.process)
                process['catalog_stack'][field]=bad
                g['profile'](process)
        for index, layer in enumerate(physical):
            process=deepcopy(self.process)
            process['catalog_stack']['layers'][index]['mm']+=0.001
            with self.subTest(layer=layer[1]),self.assertRaises(ValueError):
                g['profile'](process)

    def test_path_identity(self):
        for obj in ['vias','segments']:
            for n,row in enumerate(self.plan[obj]):
                for pos,value in enumerate(row):
                    modified=deepcopy(self.plan)
                    modified[obj][n][pos]='unexpected' if isinstance(value,str) else value+0.005
                    with self.subTest(obj=obj,n=n,pos=pos),self.assertRaises(ValueError):
                        g['check_plan'](modified,self.process)

    def test_existing_component_and_net_data_unchanged(self):
        prev,board=(parse(g[key].read_text()) for key in ('BASE','BOARD'))
        for tag in ('footprint','net','layers','gr_line','general','zone'):
            self.assertEqual(children(prev,tag),children(board,tag),tag)
        self.assertFalse(children(board,'zone'))
        self.assertEqual(len(children(board,'footprint')),166)
        self.assertEqual(len(children(board,'net')),260)
        tracks=children(board,'segment')
        self.assertEqual(Counter(one(t,'layer')[1] for t in tracks),{'F.Cu':48,'In1.Cu':5})
        self.assertEqual(Counter(float(one(t,'width')[1]) for t in tracks),{0.2:52,0.12:1})
        vias=children(board,'via')
        self.assertEqual(len(vias),4)
        for item in vias:
            self.assertEqual(item[1],'micro')
            self.assertEqual(one(item,'layers')[1:],['F.Cu','In1.Cu'])
        self.assertEqual(len({one(e,'uuid')[1] for e in tracks+vias}),57)

    def test_limits_and_holds(self):
        pro=json.loads(g['PROJECT'].read_text())
        ds=pro['board']['design_settings']
        self.assertEqual(ds['drc_exclusions'],[])
        self.assertEqual(ds['rules']['min_track_width'],0.2)
        self.assertEqual(pro['net_settings']['classes'][0]['clearance'],0.2)
        info=json.loads(g['REPORT'].read_text())
        for key in ['release','reference_plane_verified','stack_verified','physical_tests']:
            self.assertIs(info[key],False)


if __name__=='__main__':
    unittest.main()
