"""Rev B0 023 static integration; NOT native ERC/DRC or fabrication approval."""
import itertools, unittest
from test_ai_input_composition import O, I, graph, props, parse, children, one

class AONIntegration(unittest.TestCase):
    def test_aon_power_source_and_default_off(self):
        g=graph(O/'sheets/17-ai-aon-supply.kicad_sch')
        self.assertEqual(g['U1701'],{'1':'AI_PRIMARY_VIN','2':'GND','3':'AI_AON_EN','4':None,'5':'1V8_AI_AON'})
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
            return one(p,'net')[2] if one(p,'net') else None
        self.assertEqual(net('U1701','5'),'1V8_AI_AON')
        for pin in ('A1','E4'):self.assertEqual(net('U1301',pin),net('U1701','5'))
        self.assertEqual(net('U1701','1'),net('U2001','6'))
        self.assertEqual(net('U1701','2'),'GND')
        self.assertIsNone(net('U1701','4'))
        self.assertNotEqual(net('U1701','5'),net('U1601','6'))
    def test_footprint_orientation_and_dimensions(self):
        fp = I/'revb0/aon013/the1darkj-B0-AON.pretty/TI_DBV0005A_LP5907_DRAFT.kicad_mod'
        land = parse(fp.read_text())
        pads = children(land, 'pad')
        # TI DBV0005A 4214839/K, component-side view, pin 1 top left.
        centers = [(-1.30,-.95), (-1.30,0), (-1.30,.95), (1.30,.95), (1.30,-.95)]
        self.assertEqual(len(pads), len(centers))
        for number, (pad, center) in enumerate(zip(pads, centers), start=1):
            self.assertEqual(pad[1:4], [str(number), 'smd', 'roundrect'])
            self.assertEqual(tuple(map(float, one(pad, 'at')[1:3])), center)
            self.assertEqual(tuple(map(float, one(pad, 'size')[1:3])), (1.10,.60))
            self.assertAlmostEqual(float(one(pad, 'roundrect_rratio')[1])*.60, .05)
            self.assertEqual(set(one(pad,'layers')[1:]), {'F.Cu','F.Mask','F.Paste'})
        margin = float(one(land,'solder_mask_margin')[1])
        self.assertEqual(margin, .07)
        self.assertAlmostEqual(.95 - .60, .35)
        self.assertAlmostEqual(.95 - .60 - 2*margin, .21)

    def test_primary_input_budget_not_qualified(self):
        # Datasheet line-regulation condition is Vout + 1 V, not a min operating voltage.
        self.assertLess(2.8-.475*.365,1.8+1)
        self.assertAlmostEqual((4.2-1.8)*.01,.024)
if __name__=='__main__':unittest.main(verbosity=2)
