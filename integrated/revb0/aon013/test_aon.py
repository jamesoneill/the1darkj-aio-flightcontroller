import unittest,sys,math,csv
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parents[1]))
from sexpr_audit import parse,children,one,pt,audit
from pin_connect_audit import audit as pin_audit,pincoord
from n657_bga_data import NETS
S=P/'17-ai-aon-supply.kicad_sch'
def netmap():
 d=parse(S.read_text());labels={pt(one(l,'at')):l[1] for l in children(d,'global_label')};ws={}
 for w in children(d,'wire'):
  a,b=[pt(x) for x in children(one(w,'pts'),'xy')];ws[a]=labels[b]
 ws.update({pt(one(n,'at')):None for n in children(d,'no_connect')});out={}
 for i in children(d,'symbol'):
  r=one(i,'property')[2];lib=next(s for s in children(one(d,'lib_symbols'),'symbol') if s[1]==one(i,'lib_id')[1]);pos=tuple(map(float,one(i,'at')[1:]));out[r]={int(one(p,'number')[1]):ws[pincoord(p,pos)] for sub in children(lib,'symbol') for p in children(sub,'pin')}
 return out
class AON(unittest.TestCase):
 def test_pin_graph(self):
  self.assertEqual(11,pin_audit(S)['pin_total']);self.assertEqual(0,pin_audit(S)['unconnected_pin_count']);self.assertEqual({},audit(S)['copper_short_conflicts']);self.assertEqual(0,audit(S)['labels_not_on_wires'])
 def test_manufacturer_pinout(self):
  self.assertEqual({1:'AI_PRIMARY_VIN',2:'GND',3:'AI_AON_EN',4:None,5:'1V8_AI_AON'},netmap()['U1701'])
 def test_decoupling(self):
  m=netmap();self.assertEqual({1:'AI_PRIMARY_VIN',2:'GND'},m['C1701']);self.assertEqual({1:'1V8_AI_AON',2:'GND'},m['C1702'])
 def test_default_off_and_no_pilot_rail(self):
  m=netmap();self.assertEqual({1:'AI_AON_EN',2:'GND'},m['R1701']);self.assertEqual({'AI_PRIMARY_VIN','AI_AON_EN','1V8_AI_AON','GND'},set(n for p in m.values() for n in p.values() if n))
 def test_bga_interface(self):
  self.assertEqual('1V8_AI_AON',NETS['A1']);self.assertEqual('1V8_AI_AON',NETS['E4']);self.assertNotEqual(NETS['E4'],NETS['F12']);self.assertNotEqual(NETS['E4'],NETS['J1'])
 def test_bom_pinmap_consistent(self):
  with (P/'17-ai-aon-supply-pinmap.csv').open() as f:rows=list(csv.DictReader(f))
  self.assertEqual({(r,p,n) for r,pins in netmap().items() for p,n in pins.items()},{(r['ref'],int(r['pin']),r['net'] or None) for r in rows})
 def test_nominal_discharge_not_a_bound(self):
  # Typical 230 ohm, nominal capacitance includes two BGA 100nF caps.
  t=230*1.2e-6*math.log(1.8/0.6);self.assertAlmostEqual(t*1e6,303.21699,places=4)
  # The no-load typical RC alone exceeds 250us; bench shutdown tracking is required.
  self.assertGreater(t,250e-6)
if __name__=='__main__':unittest.main(verbosity=2)
