"""030 upstream charger permission; static connectivity and electrical screens only."""
import csv, hashlib, json, subprocess, sys, unittest
from itertools import product
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
from revb0.brownout019.brownout_screen import corners
S=O/'sheets'; F='23-ai-startup-permission.kicad_sch'; P=I/'revb0/startup030'
LOCAL='/23-ai-startup-permission/START_SENSE_LOCAL'
EXPECTED={'U2401':{'1':'AI_RESERVOIR_EN','2':'GND','3':'AI_CHARGE_REQUEST','4':None,'5':LOCAL,'6':'VBAT'},'R2401':{'1':'VBAT','2':LOCAL},'R2402':{'1':LOCAL,'2':'GND'},'R2403':{'1':'VBAT','2':'AI_RESERVOIR_EN'},'R2404':{'1':'AI_CHARGE_REQUEST','2':'GND'},'C2401':{'1':LOCAL,'2':'GND'},'C2402':{'1':'VBAT','2':'GND'}}
BASE='c2946bd'
def previous(path): return subprocess.check_output(['git','show',BASE+':'+str(path.relative_to(R))],cwd=R)
class Startup(unittest.TestCase):
 def test_exact_graph(self):
  self.assertEqual(graph(S/F),EXPECTED);self.assertEqual(graph(P/F),EXPECTED);self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
 def test_charger_only_control(self):
  self.assertEqual(graph(S/'20-ai-holdup-input.kicad_sch')['U2201']['3'],'AI_RESERVOIR_EN');self.assertEqual(graph(S/'20-ai-holdup-input.kicad_sch')['R2202'],{'1':'AI_RESERVOIR_EN','2':'GND'})
  labels={f.name:{l[1] for l in children(parse(f.read_text()),'global_label')} for f in S.glob('*.kicad_sch')}
  self.assertEqual({k for k,v in labels.items() if 'AI_CHARGE_REQUEST' in v},{F});self.assertEqual({k for k,v in labels.items() if 'AI_RESERVOIR_EN' in v},{F,'20-ai-holdup-input.kicad_sch'})
  self.assertEqual(labels[F],{'AI_CHARGE_REQUEST','AI_RESERVOIR_EN','VBAT','GND'})
 def test_static_default_off(self):
  # MR internal pull-up minimum 70k; external initial +/-1% screen.
  self.assertLess(10100/(70000+10100),.3)
  # RESET VOL max at 1mA over 1.8-6.5V. Worst external pullup <1mA.
  self.assertLess(4.2/9900+.5e-6,.001);self.assertLess(.4,.66)
 def test_static_enable_high(self):
  # Both resistors +/-1%; 300nA RESET leakage and 0.5uA EN input current as static endpoint screen.
  def vout(v,rt,rb): return (v/rt-.8e-6)/(1/rt+1/rb)
  lo=min(vout(2.5,rt,rb) for rt,rb in product((9900,10100),repeat=2))
  self.assertAlmostEqual(lo,1.2335004);self.assertGreater(lo,1.1)
  self.assertGreater(min(corners()),3.28);self.assertGreater(max(corners())*1.03,3.56)
 def test_no_hardware_timing_claim(self):
  # A continuing request can restart after recovery; there is no hardware latch here.
  # Typical assertion delay is not a guaranteed shutdown budget.
  self.assertLess(17.6e-6*(3.28**2-3.11605**2)/(2*.5),20e-6)
 def test_bom_and_placed_pad_mapping(self):
  b=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text());parts={props(p).get('Reference'):p for p in children(b,'footprint')}
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  for r,pins in EXPECTED.items():
   self.assertEqual(pins,{p[1]:one(p,'net')[2] if one(p,'net') else None for p in children(parts[r],'pad')});self.assertEqual(one(parts[r],'layer')[1],'B.Cu');self.assertTrue(rows[r]['candidate_mpn']);self.assertEqual(rows[r]['production_approved'],'NO')
  self.assertEqual(sum(map(len,EXPECTED.values())),18);self.assertFalse(children(b,'segment'));self.assertFalse(children(b,'via'))
 def test_preserve_previous_placement_and_pins(self):
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(previous(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']};self.assertEqual(a,{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(EXPECTED))
  def pads(t):return {props(p)['Reference']:{x[1]:one(x,'net')[2] if one(x,'net') else None for x in children(p,'pad')} for p in children(parse(t),'footprint')}
  pcb=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';old=pads(previous(pcb).decode());new=pads(pcb.read_text());self.assertEqual(old,{r:new[r] for r in old})
  for f in S.glob('*.kicad_sch'):
   if f.name==F:continue
   before=previous(f)
   if f.name=='20-ai-holdup-input.kicad_sch':self.assertEqual(before.decode().replace('TPS2553 EN defaults low via R2202; no sequencer driver yet.','TPS2553 EN uses R2202 and 030 upstream startup guard; no request driver.'),f.read_text())
   else:self.assertEqual(before,f.read_bytes())
 def test_deterministic_generator(self):
  paths=[x for x in P.rglob('*') if x.is_file() and x.suffix!='.py' and '__pycache__' not in x.parts];before={x:hashlib.sha256(x.read_bytes()).hexdigest() for x in paths};subprocess.run([sys.executable,str(P/'generate_startup.py')],check=True);self.assertEqual(before,{x:hashlib.sha256(x.read_bytes()).hexdigest() for x in paths})
if __name__=='__main__':unittest.main(verbosity=2)
