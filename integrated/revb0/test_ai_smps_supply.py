#!/usr/bin/env python3
"""Static review, not electrical ERC or hardware tests."""
import csv, math, subprocess, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from sexpr_audit import parse, one, children, pt, audit
from pin_connect_audit import pincoord, audit as pin_audit
S=HERE/'15-ai-smps-supply.kicad_sch'
EXPECTED={'U1501':{'1':'AI_SMPS_EN','2':'AI_SMPS_PG_TEST','3':'AI_1V8_SMPS_INPUT','4':'GND','5':'AI_1V8_BUCK_SW','6':'AI_PRIMARY_VIN'},'L1501':{'1':'AI_1V8_BUCK_SW','2':'AI_1V8_SMPS_INPUT'},'C1501':{'1':'AI_PRIMARY_VIN','2':'GND'},'C1502':{'1':'AI_1V8_SMPS_INPUT','2':'GND'},'C1503':{'1':'AI_1V8_SMPS_INPUT','2':'GND'},'R1501':{'1':'AI_SMPS_EN','2':'GND'},'R1502':{'1':'AI_1V8_SMPS_INPUT','2':'AI_SMPS_PG_TEST'},'TP1501':{'1':'AI_SMPS_PG_TEST'}}

def read_graph():
    d=parse(S.read_text()); libs={s[1]:[p for sub in children(s,'symbol') for p in children(sub,'pin')] for s in children(one(d,'lib_symbols'),'symbol')}
    labels={pt(one(l,'at')):l[1] for k in ('label','global_label') for l in children(d,k)}
    edges=[tuple(pt(p) for p in children(one(w,'pts'),'xy')) for w in children(d,'wire')]
    graph={}; consumed=[]
    for sym in children(d,'symbol'):
        ref=next(p[2] for p in children(sym,'property') if p[1]=='Reference'); graph[ref]={}
        for pin in libs[one(sym,'lib_id')[1]]:
            q=pincoord(pin,tuple(map(float,one(sym,'at')[1:])))
            other=[b if a==q else a for a,b in edges if q in (a,b)]
            assert len(other)==1,(ref,q,other)
            assert other[0] in labels
            consumed.append(other[0]); graph[ref][one(pin,'number')[1]]=labels[other[0]]
    assert len(consumed)==len(set(consumed))==len(labels)==len(edges)==19
    return graph,d

class SupplyTest(unittest.TestCase):
    def test_exact_connectivity(self): self.assertEqual(read_graph()[0],EXPECTED)
    def test_global_scope(self):
        d=read_graph()[1]
        self.assertEqual({l[1] for l in children(d,'global_label')},{'AI_PRIMARY_VIN','GND','AI_1V8_SMPS_INPUT','AI_SMPS_EN'})
        self.assertEqual({l[1] for l in children(d,'label')},{'AI_1V8_BUCK_SW','AI_SMPS_PG_TEST'})
    def test_geometry(self):
        r=audit(S); p=pin_audit(S)
        self.assertEqual(r['copper_short_conflicts'],{});self.assertEqual(r['labels_not_on_wires'],0)
        self.assertEqual(p['unconnected_pin_count'],0);self.assertEqual(p['unknown_symbols'],[]);self.assertEqual(p['pin_total'],19)
    def test_bom_pinmap(self):
        with (HERE/'15-ai-smps-supply-pinmap.csv').open() as f:
            actual={(r['ref'],r['pin']):r['net'] for r in csv.DictReader(f)}
        self.assertEqual(actual,{(r,p):n for r,pins in EXPECTED.items() for p,n in pins.items()})
        with (HERE/'15-ai-smps-supply-bom.csv').open() as f: bom=list(csv.DictReader(f))
        self.assertEqual({r['ref'] for r in bom},set(EXPECTED));self.assertTrue(all(r['qty_four']=='4' and 'DRAFT' in r['status'] for r in bom))
        self.assertEqual(next(r for r in bom if r['ref']=='L1501')['draft_footprint'],'the1darkj-B0-Power010:Coilcraft_XFL4015_DRAFT')
    def test_regeneration(self):
        files=[S,*HERE.glob('15-ai-smps-supply-*.csv'),HERE/'The1DarkJ_B0_SMPS_Power.kicad_sym',HERE/'15-ai-smps-supply.kicad_pro']
        before={p:p.read_bytes() for p in files};subprocess.run([sys.executable,str(HERE/'generate_ai_smps_supply.py')],check=True)
        self.assertEqual(before,{p:p.read_bytes() for p in files})
    def test_footprint_pad_geometry(self):
        fp=parse((HERE/'the1darkj-B0-Power010.pretty/TI_DMQ0006A_DRAFT.kicad_mod').read_text())
        actual={p[1]:(tuple(map(float,one(p,'at')[1:])),tuple(map(float,one(p,'size')[1:]))) for p in children(fp,'pad')}
        expected={str(i+1):((-.65,y),(.6,.25)) for i,y in enumerate((-.5,0,.5))}
        expected.update({str(i+4):((.45,y),(1,.2)) for i,y in enumerate((.5,0,-.5))})
        self.assertEqual(actual,expected)
        self.assertAlmostEqual(.65+.45-(.6+1)/2,.3)
        self.assertEqual(len(children(fp,'pad')),6)
    def test_inductor_land_pattern(self):
        # Coilcraft Doc 769-2, 2026-03-10. Pin 1 is the start lead; drawing rotated 180 deg.
        fp=parse((HERE/'the1darkj-B0-Power010.pretty/Coilcraft_XFL4015_DRAFT.kicad_mod').read_text())
        pads={p[1]:p for p in children(fp,'pad')}
        self.assertEqual(set(pads),{'1','2'})
        for pin,x in [('1',-1.185),('2',1.185)]:
            self.assertEqual(tuple(map(float,one(pads[pin],'at')[1:])),(x,0))
            self.assertEqual(tuple(map(float,one(pads[pin],'size')[1:])),(.98,3.4))
            self.assertEqual(set(one(pads[pin],'layers')[1:]),{'F.Cu','F.Paste','F.Mask'})
        self.assertAlmostEqual(2.37-.98,1.39)
        courtyard=[r for r in children(fp,'fp_rect') if one(r,'layer')[1]=='F.CrtYd']
        self.assertEqual(len(courtyard),1)
        self.assertEqual(tuple(map(float,one(courtyard[0],'start')[1:])),(-2.4,-2.4))
        self.assertEqual(tuple(map(float,one(courtyard[0],'end')[1:])),(2.4,2.4))
        self.assertEqual(read_graph()[0]['L1501']['1'],'AI_1V8_BUCK_SW')
    def test_screening_not_guarantee(self):
        # Datasheet PWM DC accuracy, not ripple / PSM / transient.
        self.assertGreaterEqual(1.78,1.62);self.assertLessEqual(1.82,1.89)
        # TI 10uF minimum effective local output. Table 8-3 nominal corner assumption only.
        self.assertGreaterEqual(20*.8*.65,10)
        # Equation 6/7 ideal continuous conduction ripple, 4.2V stress, effective L and assumed nominal f.
        ripple=1.8*(1-1.8/4.2)/(.47e-6*.7*2.2e6)
        self.assertAlmostEqual(ripple,1.421,places=3)
        self.assertLess(1.5+ripple/2,3) # design stress, not switch or inductor current rating
    def test_default_off(self):
        g,_=read_graph();self.assertEqual(g['R1501'],{'1':'AI_SMPS_EN','2':'GND'})
        self.assertNotIn('AI_PRIMARY_VIN',g['R1501'].values())
        self.assertEqual(g['R1502']['1'],'AI_1V8_SMPS_INPUT') # no always-on pullup
        self.assertNotIn('AI_UART_ISO_EN',{n for pins in g.values() for n in pins.values()})
    def test_reference_uniqueness(self):
        for path in HERE.parent.glob('[0-9][0-9]-*.kicad_sch'):
            d=parse(path.read_text()); refs={p[2] for s in children(d,'symbol') for p in children(s,'property') if p[1]=='Reference'}
            self.assertFalse(set(EXPECTED)&refs,path)
if __name__=='__main__':unittest.main(verbosity=2)
