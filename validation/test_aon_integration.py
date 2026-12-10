"""Rev B0 023 static integration; NOT native ERC/DRC or fabrication approval."""
import itertools, math, unittest
from test_ai_input_composition import O, I, graph, props, parse, children, one

class AONIntegration(unittest.TestCase):
    def test_aon_power_source_and_default_off(self):
        g=graph(O/'sheets/17-ai-aon-supply.kicad_sch')
        self.assertEqual(g['U1701'],{'1':'1V8_AI_AON','2':'GND','3':'AI_AON_EN','4':'AI_PRIMARY_VIN','5':'GND'})
        self.assertEqual(g['R1701'],{'1':'AI_AON_EN','2':'GND'})
        owners=[]
        for path in sorted((O/'sheets').glob('*.kicad_sch')):
            if 'AI_AON_EN' in [l[1] for l in children(parse(path.read_text()),'global_label')]:owners.append(path.name)
        self.assertEqual(owners,['17-ai-aon-supply.kicad_sch'])
    def test_board_aon_pdr_connection(self):
        d=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text())
        parts={props(f).get('Reference'):f for f in children(d,'footprint')}
        def net(ref,pin):
            p=next(p for p in children(parts[ref],'pad') if p[1]==pin)
            return one(p,'net')[2]
        self.assertEqual(net('U1701','1'),'1V8_AI_AON')
        for pin in ('A1','E4'):self.assertEqual(net('U1301',pin),net('U1701','1'))
        self.assertEqual(net('U1701','4'),net('U2001','6'))
        self.assertEqual(net('U1701','5'),'GND')
        self.assertNotEqual(net('U1701','1'),net('U1601','6'))
    def test_footprint_orientation_and_dimensions(self):
        fp=I/'revb0/aon013/the1darkj-B0-AON.pretty/ST_DFN4_1x1_LD39020_DRAFT.kicad_mod'
        d=parse(fp.read_text()); pads={p[1]:p for p in children(d,'pad')}
        self.assertEqual(set(pads),set('12345'))
        all_pts=[]
        for n,quadrant in [('1',(-1,1)),('2',(1,1)),('3',(1,-1)),('4',(-1,-1)),('5',(0,0))]:
            p=pads[n];self.assertEqual(p[3],'custom');x,y=map(float,one(p,'at')[1:3])
            self.assertEqual((x,y),(quadrant[0]*.45,quadrant[1]*.4))
            pts=[(float(v[1])+x,float(v[2])+y) for v in children(one(one(one(p,'primitives'),'gr_poly'),'pts'),'xy')]
            self.assertEqual(len(pts),5);all_pts+=pts
            if n!='5':
                self.assertAlmostEqual(max(v[0] for v in pts)-min(v[0] for v in pts),.33)
                self.assertAlmostEqual(max(v[1] for v in pts)-min(v[1] for v in pts),.30)
            else:self.assertAlmostEqual(max(v[1] for v in pts),.56/math.sqrt(2),places=6)
        self.assertAlmostEqual(max(x for x,y in all_pts)-min(x for x,y in all_pts),1.08)
        self.assertAlmostEqual(max(y for x,y in all_pts)-min(y for x,y in all_pts),.95)
    def test_primary_input_budget_not_qualified(self):
        # Datasheet line-regulation condition is Vout + 1 V, not a min operating voltage.
        self.assertLess(2.8-.475*.365,1.8+1)
        self.assertAlmostEqual((4.2-1.8)*.01,.024)
if __name__=='__main__':unittest.main(verbosity=2)
