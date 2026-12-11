#!/usr/bin/env python3
"""Static review, not electrical ERC or hardware tests."""
import csv, math, subprocess, sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent))
from sexpr_audit import parse, one, children, pt, audit
from pin_connect_audit import pincoord, audit as pin_audit
S=HERE/'16-ai-main-supply.kicad_sch'
EXPECTED={'U1601':{'1':'AI_MAIN_EN','2':'AI_PRIMARY_VIN','3':'GND','4':'AI_MAIN_FB','5':'AI_MAIN_PG_TEST','6':'3V3_AI_MAIN','7':'AI_MAIN_SW2','8':'GND','9':'AI_MAIN_SW1','10':'AI_PRIMARY_VIN'},'L1601':{'1':'AI_MAIN_SW1','2':'AI_MAIN_SW2'},'R1601':{'1':'3V3_AI_MAIN','2':'AI_MAIN_FB'},'R1602':{'1':'AI_MAIN_FB','2':'GND'},'R1603':{'1':'3V3_AI_MAIN','2':'AI_MAIN_PG_TEST'},'C1601':{'1':'AI_PRIMARY_VIN','2':'GND'},'C1602':{'1':'3V3_AI_MAIN','2':'GND'},'C1603':{'1':'3V3_AI_MAIN','2':'GND'},'TP1601':{'1':'AI_MAIN_PG_TEST'},'R1604':{'1':'AI_MAIN_EN','2':'GND'}}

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
    assert len(consumed)==len(set(consumed))==len(labels)==len(edges)==27
    return graph,d

class SupplyTest(unittest.TestCase):
    def test_exact_connectivity(self): self.assertEqual(read_graph()[0],EXPECTED)
    def test_global_scope(self):
        d=read_graph()[1]
        self.assertEqual({l[1] for l in children(d,'global_label')},{'AI_PRIMARY_VIN','GND','3V3_AI_MAIN','AI_MAIN_EN'})
        self.assertEqual({l[1] for l in children(d,'label')},{'AI_MAIN_FB','AI_MAIN_SW1','AI_MAIN_SW2','AI_MAIN_PG_TEST'})
    def test_geometry(self):
        r=audit(S); p=pin_audit(S)
        self.assertEqual(r['copper_short_conflicts'],{});self.assertEqual(r['labels_not_on_wires'],0)
        self.assertEqual(p['unconnected_pin_count'],0);self.assertEqual(p['unknown_symbols'],[]);self.assertEqual(p['pin_total'],27)
    def test_bom_pinmap(self):
        with (HERE/'16-ai-main-supply-pinmap.csv').open() as f:
            actual={(r['ref'],r['pin']):r['net'] for r in csv.DictReader(f)}
        self.assertEqual(actual,{(r,p):n for r,pins in EXPECTED.items() for p,n in pins.items()})
        with (HERE/'16-ai-main-supply-bom.csv').open() as f: bom=list(csv.DictReader(f))
        self.assertEqual({r['ref'] for r in bom},set(EXPECTED));self.assertTrue(all(r['qty_four']=='4' and 'DRAFT' in r['status'] for r in bom))
        self.assertEqual(next(r for r in bom if r['ref']=='L1601')['draft_footprint'],'the1darkj-B0-Primary011:Murata_DFE201612E_DRAFT')
    def test_regeneration(self):
        files=[S,*HERE.glob('16-ai-main-supply-*.csv'),HERE/'The1DarkJ_B0_AI_Main.kicad_sym',HERE/'16-ai-main-supply.kicad_pro',HERE/'sym-lib-table']
        before={p:p.read_bytes() for p in files};subprocess.run([sys.executable,str(HERE/'generate_ai_main_supply.py')],check=True)
        self.assertEqual(before,{p:p.read_bytes() for p in files})
    def test_screening_not_guarantee(self):
        from primary_margin import evaluate
        r=evaluate()
        self.assertAlmostEqual(r['nominal_v'],3.3076923,places=6)
        self.assertGreater(r['margin_v'],.05)
        self.assertLess(r['old_margin_v'],0)
        self.assertLess(r['high_v'],3.37)
        # TI table: 7uF effective output minimum; assumed 20% tolerance and 50% DC derate only (not a vendor curve).
        self.assertGreater(44*.8*.5,7)
    def test_feedback_parts_match_cad_and_bom(self):
        _,d=read_graph()
        props={p['Reference']:p for sym in children(d,'symbol') for p in [{v[1]:v[2] for v in children(sym,'property')}]}
        with (HERE/'16-ai-main-supply-bom.csv').open() as f: bom={r['ref']:r for r in csv.DictReader(f)}
        for ref,value,mpn in [('R1601','51.1k 0.1%','RT0402BRD0751K1L'),('R1602','9.1k 0.1%','RT0402BRD079K1L')]:
            self.assertEqual(props[ref]['Value'],value)
            self.assertEqual(props[ref]['MPN'],mpn)
            self.assertEqual(bom[ref]['value'],value)
            self.assertEqual(bom[ref]['candidate_mpn'],mpn)
            self.assertEqual(bom[ref]['draft_footprint'],'Resistor_SMD:R_0402_1005Metric')
    def test_default_off_and_independent(self):
        graph,d=read_graph()
        self.assertEqual(graph['R1604'],{'1':'AI_MAIN_EN','2':'GND'})
        self.assertEqual(graph['U1601']['1'],'AI_MAIN_EN')
        self.assertEqual(graph['U1601']['2'],'AI_PRIMARY_VIN')
        self.assertEqual(graph['R1603']['1'],'3V3_AI_MAIN')
        # The entire supply has no pilot rail, auxiliary enable, or control signal.
        nets={n for pins in graph.values() for n in pins.values()}
        self.assertTrue(nets.isdisjoint({'+3V3_FC','+3V3_ELRS','3V3_VIDEO','+5V_VIDEO','AI_UART_ISO_EN','AI_SMPS_EN','1V8_AI_AON'}))
    def test_boost_screening(self):
        # TI equation 2: assumed 0.5A output, 2.8V input, 85% efficiency,
        # 0.37uH effective and 2.1MHz nominal. Not a worst-case guarantee.
        vout=3.3076923077; vin=2.8; iout=.5; eta=.85; duty=1-vin/vout
        peak=iout/(eta*(1-duty))+vin*duty/(2*.37e-6*2.1e6)
        self.assertGreater(peak,.5);self.assertLess(peak*1.2,5.5)
        self.assertAlmostEqual(vout*iout/(eta*vin),.695,places=3)
    def test_reference_footprints(self):
        lib=HERE/'the1darkj-B0-Primary011.pretty'
        def pad_data(p):
            d=parse(p.read_text()); return [(n[1],tuple(map(float,one(n,'at')[1:])),tuple(map(float,one(n,'size')[1:])),one(n,'layers')[1:]) for n in children(d,'pad')]
        a=pad_data(lib/'TI_DLA0010A_DRAFT.kicad_mod')
        expected={str(i+1):((-.9,y),(.6,.25)) for i,y in enumerate((-1,-.5,0,.5,1))}
        expected.update({str(i):((.75,y),(.9,.25)) for i,y in [(6,1),(7,.5),(9,-.5),(10,-1)]})
        expected['8']=((.55,0),(1.3,.25))
        self.assertEqual({n:(xy,wh) for n,xy,wh,ls in a if 'F.Cu' in ls},expected)
        self.assertEqual([(xy,wh) for n,xy,wh,ls in a if n==''],[((.175,0),(.55,.25)),((.925,0),(.55,.25))])
        self.assertNotIn('F.Paste',next(ls for n,xy,wh,ls in a if n=='8'))
        b=pad_data(lib/'Murata_DFE201612E_DRAFT.kicad_mod')
        self.assertEqual({n:(xy,wh) for n,xy,wh,ls in b},{'1':((-.8,0),(.8,1.8)),'2':((.8,0),(.8,1.8))})
        self.assertAlmostEqual(.25,abs(expected['1'][0][1]-expected['2'][0][1])-.25)
        files=[*lib.glob('*.kicad_mod'),HERE/'fp-lib-table']; before={p:p.read_bytes() for p in files}
        subprocess.run([sys.executable,str(HERE/'generate_primary_footprints.py')],check=True)
        self.assertEqual(before,{p:p.read_bytes() for p in files})
    def test_reference_uniqueness(self):
        for path in HERE.parent.parent.glob('[0-9][0-9]-*.kicad_sch'):
            d=parse(path.read_text()); refs={p[2] for s in children(d,'symbol') for p in children(s,'property') if p[1]=='Reference'}
            self.assertFalse(set(EXPECTED)&refs,path)
if __name__=='__main__':unittest.main(verbosity=2)
