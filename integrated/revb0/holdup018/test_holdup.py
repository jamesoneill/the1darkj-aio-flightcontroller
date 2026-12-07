import csv, subprocess, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent))
from sexpr_audit import parse, one, children, pt, audit
from pin_connect_audit import pincoord, audit as pin_audit
from hold_up_screen import duration_s, required_f, evaluate
S=HERE/'20-ai-holdup-input.kicad_sch'
EXPECTED={'U2001':{'1':'VBAT','2':'GND','3':'AI_PRIMARY_VIN','4':'GND','5':'GND','6':'AI_PRIMARY_VIN'},'C2001':{'1':'VBAT','2':'GND'},'C2002':{'1':'AI_PRIMARY_VIN','2':'GND'},'C2003':{'1':'AI_PRIMARY_VIN','2':'GND'}}

def graph():
    d=parse(S.read_text()); libs={s[1]:[p for sub in children(s,'symbol') for p in children(sub,'pin')] for s in children(one(d,'lib_symbols'),'symbol')}
    labels={pt(one(l,'at')):l[1] for l in children(d,'global_label')}
    edges=[tuple(pt(p) for p in children(one(w,'pts'),'xy')) for w in children(d,'wire')]
    result={}; consumed=[]
    for sym in children(d,'symbol'):
        ref=next(p[2] for p in children(sym,'property') if p[1]=='Reference'); result[ref]={}
        for pin in libs[one(sym,'lib_id')[1]]:
            q=pincoord(pin,tuple(map(float,one(sym,'at')[1:])))
            other=[b if a==q else a for a,b in edges if q in (a,b)]
            assert len(other)==1,(ref,q,other)
            consumed.append(other[0]); result[ref][one(pin,'number')[1]]=labels[other[0]]
    assert len(consumed)==len(set(consumed))==len(labels)==len(edges)==12
    return result

class HoldupTest(unittest.TestCase):
    def test_pin_graph(self): self.assertEqual(graph(),EXPECTED)
    def test_independence(self):
        nets={n for pins in graph().values() for n in pins.values()}
        self.assertEqual(nets,{'VBAT','GND','AI_PRIMARY_VIN'})
        self.assertNotEqual(graph()['U2001']['1'],graph()['U2001']['6'])
    def test_static_geometry(self):
        r=audit(S);p=pin_audit(S)
        self.assertEqual(r['copper_short_conflicts'],{}); self.assertEqual(r['labels_not_on_wires'],0)
        self.assertEqual(p['unconnected_pin_count'],0); self.assertEqual(p['unknown_symbols'],[]);self.assertEqual(p['pin_total'],12)
    def test_pinmap(self):
        with (HERE/'20-ai-holdup-input-pinmap.csv').open() as f: actual={(r['ref'],r['pin']):r['net'] for r in csv.DictReader(f)}
        self.assertEqual(actual,{(r,p):n for r,pins in EXPECTED.items() for p,n in pins.items()})
    def test_bom(self):
        with (HERE/'20-ai-holdup-input-bom.csv').open() as f: bom={r['ref']:r for r in csv.DictReader(f)}
        self.assertEqual(set(bom),set(EXPECTED)); self.assertTrue(all(r['qty_four']=='4' and 'DRAFT' in r['status'] for r in bom.values()))
        d=parse(S.read_text());props={p['Reference']:p for s in children(d,'symbol') for p in [{v[1]:v[2] for v in children(s,'property')}]}
        for ref in bom:
            self.assertEqual(props[ref]['MPN'],bom[ref]['candidate_mpn']); self.assertEqual(props[ref]['Footprint'],bom[ref]['draft_footprint'])
    def test_footprint(self):
        d=parse((HERE/'the1darkj-B0-Holdup018.pretty/TI_DCK0006A_DRAFT.kicad_mod').read_text())
        pads={n[1]:(tuple(map(float,one(n,'at')[1:])),tuple(map(float,one(n,'size')[1:]))) for n in children(d,'pad')}
        self.assertEqual(pads,{str(i):((x,y),(.9,.4)) for i,x,y in [(1,-1.1,-.65),(2,-1.1,0),(3,-1.1,.65),(4,1.1,.65),(5,1.1,0),(6,1.1,-.65)]})
    def test_regeneration(self):
        files=[S,*HERE.glob('*.csv'),*HERE.glob('*.kicad_sym'),*HERE.glob('*.kicad_pro'),HERE/'sym-lib-table']; before={p:p.read_bytes() for p in files}
        subprocess.run([sys.executable,str(HERE/'generate_holdup.py')],check=True); self.assertEqual(before,{p:p.read_bytes() for p in files})
    def test_energy(self):
        self.assertAlmostEqual(duration_s(44e-6,3.5,2.8,.5)*1e6,194.04)
        self.assertAlmostEqual(required_f(.001,3.5,2.8,.5)*1e6,226.7573696)
        self.assertAlmostEqual(duration_s(required_f(.001,3.5,2.8,.5),3.5,2.8,.5),.001)
        self.assertLess(duration_s(17.6e-6,3,2.8,.5),duration_s(44e-6,3.5,2.8,.5))
        self.assertEqual(len(evaluate()),9)
    def test_invalid(self):
        for args in [(0,3.5,2.8,.5),(1,2.8,3.5,.5),(1,3.5,2.8,0),(float('nan'),3.5,2.8,.5)]:
            with self.assertRaises(ValueError): duration_s(*args)
if __name__=='__main__': unittest.main(verbosity=2)
