"""Static pin-graph and data-sheet corner checks; not a hardware qualification."""
import csv,hashlib,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]))
from sexpr_audit import parse,children,one,pt,audit
from pin_connect_audit import audit as pin_audit,pincoord
S=P/'19-ai-primary-monitor.kicad_sch'

def netmap():
    d=parse(S.read_text())
    labels={pt(one(l,'at')):l[1] for l in children(d,'global_label')}
    nc={pt(one(l,'at')) for l in children(d,'no_connect')}
    ws={}
    for w in children(d,'wire'):
        a,b=[pt(x) for x in children(one(w,'pts'),'xy')];ws[a]=labels[b]
    out={}
    for i in children(d,'symbol'):
        r=one(i,'property')[2]
        lib=next(s for s in children(one(d,'lib_symbols'),'symbol') if s[1]==one(i,'lib_id')[1])
        pos=tuple(map(float,one(i,'at')[1:]))
        out[r]={}
        for sub in children(lib,'symbol'):
            for p in children(sub,'pin'):
                q=pincoord(p,pos)
                assert (q in ws) != (q in nc)
                out[r][int(one(p,'number')[1])]='NC' if q in nc else ws[q]
    return out

class Validity(unittest.TestCase):
    def test_pin_graph(self):
        a=pin_audit(S);self.assertEqual(20,a['pin_total']);self.assertEqual(0,a['unconnected_pin_count']);self.assertEqual([],a['unknown_symbols']);self.assertEqual({},audit(S)['copper_short_conflicts']);self.assertEqual(0,audit(S)['labels_not_on_wires'])
    def test_pinout_and_ct_open(self):
        self.assertEqual({1:'AI_MAIN_VALID_RAW',2:'GND',3:'AI_PRIMARY_VIN',4:'NC',5:'3V3_AI_MAIN',6:'AI_PRIMARY_VIN'},netmap()['U1901'])
        self.assertEqual(2,len(children(parse(S.read_text()),'no_connect')))
        self.assertEqual({1:'AI_RESERVOIR_VALID_RAW',2:'GND',3:'AI_PRIMARY_VIN',4:'NC',5:'AI_PRIMARY_VIN',6:'AI_PRIMARY_VIN'},netmap()['U1902'])
    def test_local_pullup_no_pilot_supply(self):
        m=netmap();self.assertEqual({1:'AI_PRIMARY_VIN',2:'AI_MAIN_VALID_RAW'},m['R1901']);self.assertEqual({1:'AI_PRIMARY_VIN',2:'GND'},m['C1901']);self.assertEqual({'3V3_AI_MAIN','AI_PRIMARY_VIN','GND','AI_MAIN_VALID_RAW','AI_RESERVOIR_VALID_RAW','NC'},set(n for p in m.values() for n in p.values()))
    def test_discharge_monitor_interface(self):
        with (P.parent/'discharge014/18-ai-discharge-monitor-pinmap.csv').open() as f:rows=list(csv.DictReader(f))
        self.assertEqual('AI_PRIMARY_VIN',next(r['net'] for r in rows if r['ref']=='U1801' and r['pin']=='5'))
        self.assertNotIn('AI_MAIN_VALID_RAW',{r['net'] for r in rows}) # not directly wired to raw comparator outputs
    def test_bom_pinmap_consistency(self):
        with (P/'19-ai-primary-monitor-pinmap.csv').open() as f:rows=list(csv.DictReader(f))
        self.assertEqual({(r,p,n) for r,pins in netmap().items() for p,n in pins.items()},{(r['ref'],int(r['pin']),r['net']) for r in rows})
        with (P/'19-ai-primary-monitor-bom.csv').open() as f:bom=list(csv.DictReader(f))
        self.assertEqual(set(netmap()),{r['ref'] for r in bom});self.assertEqual(24,sum(int(r['qty_four']) for r in bom))
    def test_static_voltage_corner_exposes_nonrelease(self):
        # TI SBVS050N 6.5. Accuracy ±1.5%, max hysteresis 2.5% of VIT.
        lo=3.07*(1-.015);hi=3.07*(1+.015);rise=hi*1.025
        self.assertGreater(lo,3.0);self.assertGreater(lo,1.8) # TLV6700 supply min, static only
        self.assertAlmostEqual(rise,3.19395125)
        # 011's documented lower static output corner; does not guarantee release.
        self.assertLess(3.167,rise)
        self.assertLess(3.45/99000,.001) # pullup sink current below 1 mA test condition
    def test_release_delay_and_low_voltage_caveat(self):
        # 12 ms minimum CT-open release > TLV6700 450 us startup bound if common rail rises monotonically.
        self.assertGreater(.012,.000450)
        self.assertAlmostEqual(3.3**2/100000,.0001089)
        # No model asserts valid for partial power or unknown state.
        def usable(supply_known,settled,raw):return supply_known and settled and raw is True
        self.assertFalse(usable(False,True,True));self.assertFalse(usable(True,True,None))
    def test_dbv_land_pattern(self):
        f=P/'The1DarkJ_B0_Valid.pretty/TI_DBV0006A_DRAFT.kicad_mod'
        pads=children(parse(f.read_text()),'pad')
        self.assertEqual({1:(-1.3,-.95),2:(-1.3,0),3:(-1.3,.95),4:(1.3,.95),5:(1.3,0),6:(1.3,-.95)},{int(p[1]):tuple(map(float,one(p,'at')[1:])) for p in pads})
        for p in pads:
            self.assertEqual((1.1,.6),tuple(map(float,one(p,'size')[1:])));self.assertEqual(.05,float(one(p,'solder_mask_margin')[1]));self.assertAlmostEqual(.05,float(one(p,'roundrect_rratio')[1])*.6)
        self.assertAlmostEqual(.95-.6-2*.05,.25)
    def test_deterministic_generator(self):
        paths=[p for p in P.rglob('*') if p.suffix in ('.kicad_sch','.kicad_sym','.kicad_pro','.csv','.kicad_mod') or p.name.endswith('-lib-table')]
        before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        subprocess.run([sys.executable,str(P/'generate_valid.py')],check=True)
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
if __name__=='__main__':unittest.main(verbosity=2)
