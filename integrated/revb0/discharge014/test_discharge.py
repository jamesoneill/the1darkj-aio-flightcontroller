import csv,sys,unittest,subprocess,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parents[1]))
from sexpr_audit import parse,children,one,pt,audit
from pin_connect_audit import audit as pin_audit,pincoord
from n657_bga_data import NETS
S=P/'18-ai-discharge-monitor.kicad_sch'
F=P/'The1DarkJ_B0_Discharge.pretty/TI_DDC0006A_DRAFT.kicad_mod'
def netmap():
 d=parse(S.read_text());labels={pt(one(l,'at')):l[1] for l in children(d,'global_label')};ws={}
 for w in children(d,'wire'):
  a,b=[pt(x) for x in children(one(w,'pts'),'xy')];ws[a]=labels[b]
 out={}
 for i in children(d,'symbol'):
  r=one(i,'property')[2];lib=next(s for s in children(one(d,'lib_symbols'),'symbol') if s[1]==one(i,'lib_id')[1]);pos=tuple(map(float,one(i,'at')[1:]));out[r]={int(one(p,'number')[1]):ws[pincoord(p,pos)] for sub in children(lib,'symbol') for p in children(sub,'pin')}
 return out
class Monitor(unittest.TestCase):
 def test_pin_graph(self):
  self.assertEqual(16,pin_audit(S)['pin_total']);self.assertEqual(0,pin_audit(S)['unconnected_pin_count']);self.assertEqual({},audit(S)['copper_short_conflicts']);self.assertEqual(0,audit(S)['labels_not_on_wires'])
 def test_ddc_pinout(self):
  self.assertEqual({1:'AI_CORE_ABOVE_RAW',2:'GND',3:'AI_CORE_SENSE',4:'AI_SMPS_SENSE',5:'AI_PRIMARY_VIN',6:'AI_SMPS_BELOW_RAW'},netmap()['U1801'])
 def test_no_direct_supply_or_enable_connection(self):
  m=netmap();self.assertEqual({1:'AI_CORE',2:'AI_CORE_SENSE'},m['R1801']);self.assertEqual({1:'AI_1V8_SMPS_INPUT',2:'AI_SMPS_SENSE'},m['R1802']);self.assertEqual({1:'AI_PRIMARY_VIN',2:'AI_CORE_ABOVE_RAW'},m['R1803']);self.assertEqual({1:'AI_PRIMARY_VIN',2:'AI_SMPS_BELOW_RAW'},m['R1804']);self.assertEqual({1:'AI_PRIMARY_VIN',2:'GND'},m['C1801']);self.assertEqual({'AI_CORE','AI_CORE_SENSE','AI_1V8_SMPS_INPUT','AI_SMPS_SENSE','AI_PRIMARY_VIN','AI_CORE_ABOVE_RAW','AI_SMPS_BELOW_RAW','GND'},set(n for p in m.values() for n in p.values()))
 def test_bga_interfaces(self):
  self.assertEqual('AI_CORE',NETS['M5']);self.assertEqual('AI_1V8_PMU_FILTERED',NETS['F1']);self.assertEqual('AI_1V8_SMPS_INPUT',NETS['J1'])
 def test_bom_pinmap_consistency(self):
  with (P/'18-ai-discharge-monitor-pinmap.csv').open() as f:rows=list(csv.DictReader(f))
  self.assertEqual({(r,p,n) for r,pins in netmap().items() for p,n in pins.items()},{(r['ref'],int(r['pin']),r['net']) for r in rows})
  with (P/'18-ai-discharge-monitor-bom.csv').open() as f:bom=list(csv.DictReader(f))
  self.assertEqual(set(netmap()),{r['ref'] for r in bom});self.assertEqual(24,sum(int(r['qty_four']) for r in bom))
 def test_footprint_geometry(self):
  pads=children(parse(F.read_text()),'pad');self.assertEqual(6,len(pads));expected={1:(-1.35,-.95),2:(-1.35,0),3:(-1.35,.95),4:(1.35,.95),5:(1.35,0),6:(1.35,-.95)}
  self.assertEqual(expected,{int(p[1]):tuple(map(float,one(p,'at')[1:])) for p in pads})
  for p in pads:
   self.assertEqual((1.1,.6),tuple(map(float,one(p,'size')[1:])));self.assertAlmostEqual(float(one(p,'roundrect_rratio')[1])*.6,.05);self.assertEqual(.05,float(one(p,'solder_mask_margin')[1]));self.assertEqual(['F.Cu','F.Paste','F.Mask'],one(p,'layers')[1:])
  self.assertAlmostEqual(.95-.6-2*.05,.25)
 def test_threshold_static_budget(self):
  # Based on specified test points, not guaranteed input bias across all ramps or temperatures.
  error=1010*25e-9;self.assertLess(.404+error,.6);self.assertAlmostEqual(.400+error,.40002525)
  self.assertLess(3.5/9900,.003);self.assertAlmostEqual(3.3/10000,330e-6)
 def test_qualified_logic_not_raw_outputs(self):
  # Contract only; a future hardware sequencer must implement it.
  def qualified(valid,settled,shutdown,core_above,smps_below):return valid and settled and shutdown and not core_above and smps_below
  from itertools import product
  self.assertEqual(1,sum(qualified(*x) for x in product((False,True),repeat=5)))
  self.assertFalse(qualified(False,True,True,False,True)) # UVLO can imitate discharge
  self.assertFalse(qualified(True,False,True,False,True)) # startup invalid
 def test_deterministic_generator(self):
  paths=[p for p in P.rglob('*') if p.is_file() and (p.suffix in ('.kicad_sch','.kicad_mod','.kicad_sym','.kicad_pro','.csv') or p.name.endswith('-lib-table'))]
  before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};subprocess.run([sys.executable,str(P/'generate_discharge.py')],check=True);self.assertEqual(before,{p:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
if __name__=='__main__':unittest.main(verbosity=2)
