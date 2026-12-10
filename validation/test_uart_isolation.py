import sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'integrated'))
from sexpr_audit import parse,children,one,pt,audit
from pin_connect_audit import audit as pins,pincoord
from n657_bga_data import NETS
S=R/'integrated/revb0/14-ai-uart-isolation.kicad_sch'
class UART(unittest.TestCase):
 def test_geometry(self):
  self.assertEqual(18,pins(S)['pin_total']);self.assertEqual(0,pins(S)['unconnected_pin_count']);self.assertEqual({},audit(S)['copper_short_conflicts']);self.assertEqual(0,audit(S)['labels_not_on_wires'])
 def test_pin_net_mapping(self):
  d=parse(S.read_text());ls={pt(one(l,'at')):l[1] for l in children(d,'global_label')};ws={}
  for w in children(d,'wire'):
   a,b=[pt(x) for x in children(one(w,'pts'),'xy')];ws[a]=ls[b]
  actual={}
  for i in children(d,'symbol'):
   ref=one(i,'property')[2];libid=one(i,'lib_id')[1];lib=next(s for s in children(one(d,'lib_symbols'),'symbol') if s[1]==libid);pos=tuple(map(float,one(i,'at')[1:]));actual[ref]={int(one(p,'number')[1]):ws[pincoord(p,pos)] for sub in children(lib,'symbol') for p in children(sub,'pin')}
  self.assertEqual({1:'N657_UART_TX',2:'GND',3:'+3V3_FC',4:'FC_AI_RX',5:'FC_AI_TX',6:'AI_UART_ISO_EN',7:'3V3_AI_MAIN',8:'N657_UART_RX'},actual['U1401']);self.assertEqual({1:'AI_UART_ISO_EN',2:'GND'},actual['R1401']);self.assertEqual({1:'FC_AI_RX',2:'+3V3_FC'},actual['R1402']);self.assertEqual({1:'N657_UART_RX',2:'3V3_AI_MAIN'},actual['R1403']);self.assertEqual({1:'+3V3_FC',2:'GND'},actual['C1401']);self.assertEqual({1:'3V3_AI_MAIN',2:'GND'},actual['C1402'])
 def test_no_direct_bga_uart_bypass(self):
  self.assertEqual('N657_UART_TX',NETS['B14']);self.assertEqual('N657_UART_RX',NETS['B9']);self.assertNotIn('FC_AI_TX',NETS.values());self.assertNotIn('FC_AI_RX',NETS.values())
 def test_hierarchy(self):
  self.assertIn('revb0/14-ai-uart-isolation.kicad_sch',(R/'integrated/the1darkj-whoop-aio-b0.kicad_sch').read_text())
if __name__=='__main__':unittest.main()
