#!/usr/bin/env python3
"""Static review, not electrical ERC or hardware tests."""
import csv, math, subprocess, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from sexpr_audit import parse, one, children, pt, audit
from pin_connect_audit import pincoord, audit as pin_audit
S=HERE/'02b-elrs-supply.kicad_sch'
EXPECTED={'U670':{'1':'VBAT','2':'GND','3':'GND','4':'ELRS_FB','5':'ELRS_PG','6':'+3V3_ELRS','7':'ELRS_SW2','8':'GND','9':'ELRS_SW1','10':'VBAT'},'L670':{'1':'ELRS_SW1','2':'ELRS_SW2'},'R670':{'1':'+3V3_ELRS','2':'ELRS_FB'},'R671':{'1':'ELRS_FB','2':'GND'},'R672':{'1':'VBAT','2':'ELRS_PG'},'C670':{'1':'VBAT','2':'GND'},'C671':{'1':'+3V3_ELRS','2':'GND'},'C672':{'1':'+3V3_ELRS','2':'GND'},'TP670':{'1':'ELRS_PG'}}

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
    assert len(consumed)==len(set(consumed))==len(labels)==len(edges)==25
    return graph,d

class SupplyTest(unittest.TestCase):
    def test_exact_connectivity(self): self.assertEqual(read_graph()[0],EXPECTED)
    def test_global_scope(self):
        d=read_graph()[1]
        self.assertEqual({l[1] for l in children(d,'global_label')},{'VBAT','GND','+3V3_ELRS'})
        self.assertEqual({l[1] for l in children(d,'label')},{'ELRS_FB','ELRS_SW1','ELRS_SW2','ELRS_PG'})
    def test_geometry(self):
        r=audit(S); p=pin_audit(S)
        self.assertEqual(r['copper_short_conflicts'],{});self.assertEqual(r['labels_not_on_wires'],0)
        self.assertEqual(p['unconnected_pin_count'],0);self.assertEqual(p['unknown_symbols'],[]);self.assertEqual(p['pin_total'],25)
    def test_bom_pinmap(self):
        with (HERE/'02b-elrs-supply-pinmap.csv').open() as f:
            actual={(r['ref'],r['pin']):r['net'] for r in csv.DictReader(f)}
        self.assertEqual(actual,{(r,p):n for r,pins in EXPECTED.items() for p,n in pins.items()})
        with (HERE/'02b-elrs-supply-bom.csv').open() as f: bom=list(csv.DictReader(f))
        self.assertEqual({r['ref'] for r in bom},set(EXPECTED));self.assertTrue(all(r['qty_four']=='4' and 'DRAFT' in r['status'] for r in bom))
        self.assertEqual(next(r for r in bom if r['ref']=='L670')['draft_footprint'],'the1darkj-B0-Primary011:Murata_DFE201612E_DRAFT')
    def test_regeneration(self):
        files=[S,*HERE.glob('02b-elrs-supply-*.csv'),HERE/'The1DarkJ_B0_ELRS_Power.kicad_sym',HERE/'02b-elrs-supply.kicad_pro']
        before={p:p.read_bytes() for p in files};subprocess.run([sys.executable,str(HERE/'generate_elrs_supply.py')],check=True)
        self.assertEqual(before,{p:p.read_bytes() for p in files})
    def test_screening_not_guarantee(self):
        # Nominal + independent PWM resistor/FB corners; abs bias bounded separately.
        nom=.5*(1+511/91); low=.495*(1+511*.99/(91*1.01))-.0000001*511000*1.01; high=.505*(1+511*1.01/(91*.99))+.0000001*511000*1.01
        self.assertAlmostEqual(nom,3.3076923,places=6);self.assertGreater(low,3.15);self.assertLess(high,3.46)
        # TI table: 7uF effective output minimum; assumed 20% tolerance and 50% DC derate only (not a vendor curve).
        self.assertGreater(44*.8*.5,7)
    def test_reference_uniqueness(self):
        for path in HERE.parent.glob('[0-9][0-9]-*.kicad_sch'):
            d=parse(path.read_text()); refs={p[2] for s in children(d,'symbol') for p in children(s,'property') if p[1]=='Reference'}
            self.assertFalse(set(EXPECTED)&refs,path)
if __name__=='__main__':unittest.main(verbosity=2)
