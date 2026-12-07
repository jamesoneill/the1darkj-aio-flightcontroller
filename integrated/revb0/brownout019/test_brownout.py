"""Static pin-graph and data-sheet corner checks; not a hardware qualification."""
import csv,hashlib,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]))
from sexpr_audit import parse,children,one,pt,audit
from pin_connect_audit import audit as pin_audit,pincoord
S=P/'21-ai-battery-monitor.kicad_sch'

def netmap():
    d=parse(S.read_text())
    labels={pt(one(l,'at')):l[1] for l in children(d,'global_label')+children(d,'label')}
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
        a=pin_audit(S);self.assertEqual(16,a['pin_total']);self.assertEqual(0,a['unconnected_pin_count']);self.assertEqual([],a['unknown_symbols']);self.assertEqual({},audit(S)['copper_short_conflicts']);self.assertEqual(0,audit(S)['labels_not_on_wires'])
    def test_exact_graph(self):
        self.assertEqual(netmap(),{'U2101':{1:'AI_BATTERY_OK_RAW',2:'GND',3:'AI_PRIMARY_VIN',4:'NC',5:'BAT_SENSE_LOCAL',6:'AI_PRIMARY_VIN'},'R2101':{1:'VBAT',2:'BAT_SENSE_LOCAL'},'R2102':{1:'BAT_SENSE_LOCAL',2:'GND'},'R2103':{1:'AI_PRIMARY_VIN',2:'AI_BATTERY_OK_RAW'},'C2101':{1:'BAT_SENSE_LOCAL',2:'GND'},'C2102':{1:'AI_PRIMARY_VIN',2:'GND'}})
    def test_holdup_interface(self):
        with (P.parent/'holdup018/20-ai-holdup-input-pinmap.csv').open() as f: rows=list(csv.DictReader(f))
        pins={r['pin']:r['net'] for r in rows if r['ref']=='U2001'}
        self.assertEqual(pins['1'],'AI_CHARGE_LOCAL');self.assertEqual(pins['6'],'AI_PRIMARY_VIN')
        self.assertEqual({r['pin']:r['net'] for r in rows if r['ref']=='U2201'}['1'],'VBAT')
        self.assertNotIn('AI_BATTERY_OK_RAW',{r['net'] for r in rows})
    def test_local_sense_and_nc(self):
        d=parse(S.read_text());self.assertEqual(1,len(children(d,'no_connect')))
        self.assertNotIn('BAT_SENSE_LOCAL',{x[1] for x in children(d,'global_label')})
        self.assertEqual({'VBAT','GND','AI_PRIMARY_VIN','AI_BATTERY_OK_RAW'},{x[1] for x in children(d,'global_label')})
    def test_bom_pinmap_consistency(self):
        with (P/'21-ai-battery-monitor-pinmap.csv').open() as f:rows=list(csv.DictReader(f))
        self.assertEqual({(r,p,n) for r,pins in netmap().items() for p,n in pins.items()},{(r['ref'],int(r['pin']),r['net']) for r in rows})
        with (P/'21-ai-battery-monitor-bom.csv').open() as f:bom=list(csv.DictReader(f))
        self.assertEqual(set(netmap()),{r['ref'] for r in bom});self.assertEqual(24,sum(int(r['qty_four']) for r in bom))
        props={p['Reference']:p for i in children(parse(S.read_text()),'symbol') for p in [{v[1]:v[2] for v in children(i,'property')}]}
        for r in bom:
            self.assertEqual(r['candidate_mpn'],props[r['ref']]['MPN']);self.assertEqual(r['draft_footprint'],props[r['ref']]['Footprint'])
    def test_voltage_corner(self):
        from brownout_screen import corners,falling_rc_s
        c=list(corners());self.assertEqual(16,len(c));self.assertTrue(3.27<min(c)<3.30);self.assertTrue(3.45<max(c)<3.47)
        self.assertGreater(max(c)*1.03,3.5)
        self.assertGreater(falling_rc_s(4.2,0,min(c)),0)
        with self.assertRaises(ValueError):falling_rc_s(4.2,3.9,min(c))
    def test_no_timing_guarantee(self):
        from brownout_screen import corners
        # Even without other losses, low-voltage case leaves little energy after a typical assertion delay.
        self.assertLess(17.6e-6*(3.0**2-2.8**2)/(2*.5),21e-6)
        self.assertGreater(min(corners()),3.0)
    def test_dbv_land_pattern(self):
        f=P/'The1DarkJ_B0_Brownout.pretty/TI_DBV0006A_DRAFT.kicad_mod'
        pads=children(parse(f.read_text()),'pad')
        self.assertEqual({1:(-1.3,-.95),2:(-1.3,0),3:(-1.3,.95),4:(1.3,.95),5:(1.3,0),6:(1.3,-.95)},{int(p[1]):tuple(map(float,one(p,'at')[1:])) for p in pads})
        for p in pads:
            self.assertEqual((1.1,.6),tuple(map(float,one(p,'size')[1:])));self.assertEqual(.05,float(one(p,'solder_mask_margin')[1]));self.assertAlmostEqual(.05,float(one(p,'roundrect_rratio')[1])*.6)
        self.assertAlmostEqual(.95-.6-2*.05,.25)
    def test_deterministic_generator(self):
        paths=[p for p in P.rglob('*') if p.suffix in ('.kicad_sch','.kicad_sym','.kicad_pro','.csv','.kicad_mod') or p.name.endswith('-lib-table')]
        before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
        subprocess.run([sys.executable,str(P/'generate_brownout.py')],check=True)
        self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
if __name__=='__main__':unittest.main(verbosity=2)
