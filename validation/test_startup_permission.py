"""031 restart-inhibit topology and ideal logic model; not physical timing qualification."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv, hashlib, json, subprocess, sys, unittest
from itertools import product
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
from revb0.brownout019.brownout_screen import corners
S=O/'sheets'; F='23-ai-startup-permission.kicad_sch'; P=I/'revb0/startup030'
LOCAL='/23-ai-startup-permission/'
SENSE=LOCAL+'START_SENSE_LOCAL'; VALID=LOCAL+'START_BAT_VALID_LOCAL'; ARMED=LOCAL+'START_ARMED_LOCAL'
EXPECTED={
 'U2401':{'1':VALID,'2':'GND','3':'VBAT','4':None,'5':SENSE,'6':'VBAT'},
 'R2401':{'1':'VBAT','2':SENSE},'R2402':{'1':SENSE,'2':'GND'},'R2403':{'1':'VBAT','2':VALID},
 'R2404':{'1':'AI_CHARGE_REQUEST','2':'GND'},'C2401':{'1':SENSE,'2':'GND'},'C2402':{'1':'VBAT','2':'GND'},
 'U2402':{'1':'AI_CHARGE_REQUEST','2':'VBAT','3':None,'4':'GND','5':ARMED,'6':VALID,'7':'VBAT','8':'VBAT'},
 'U2403':{'1':'AI_CHARGE_REQUEST','2':ARMED,'3':'GND','4':'AI_RESERVOIR_EN','5':'VBAT'},
 'C2403':{'1':'VBAT','2':'GND'},'C2404':{'1':'VBAT','2':'GND'}}
NEW={'U2402','U2403','C2403','C2404'}
BASE='0c10e25622c3515da05c89be7c323ef41f767216'
def previous(path): return subprocess.check_output(['git','show',BASE+':'+str(path.relative_to(R))],cwd=R)
def step(q,prev_req,valid,req):
 # Discrete ordered events: reset state is applied before the clock edge. Real coincident reset recovery/clock aperture excluded.
 q=False if not valid else True if req and not prev_req else q
 return q, bool(q and req)
class Startup(unittest.TestCase):
 def test_exact_graph(self):
  self.assertEqual(graph(S/F),EXPECTED);self.assertEqual(graph(P/F),EXPECTED);self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
 def test_charger_only_control(self):
  self.assertEqual(graph(S/'20-ai-holdup-input.kicad_sch')['U2201']['3'],'AI_RESERVOIR_EN');self.assertEqual(graph(S/'20-ai-holdup-input.kicad_sch')['R2202'],{'1':'AI_RESERVOIR_EN','2':'GND'})
  labels={f.name:{l[1] for l in children(parse(f.read_text()),'global_label')} for f in S.glob('*.kicad_sch')}
  self.assertEqual({k for k,v in labels.items() if 'AI_CHARGE_REQUEST' in v},{F});self.assertEqual({k for k,v in labels.items() if 'AI_RESERVOIR_EN' in v},{F,'20-ai-holdup-input.kicad_sch'})
  self.assertEqual(labels[F],{'AI_CHARGE_REQUEST','AI_RESERVOIR_EN','VBAT','GND'})
 def test_stable_endpoint_screen(self):
  # Nexperia logic tables: 2.7–3.6V VIH=2V,VIL=.8V. TI supervisor low <=.4V under specified 1mA test.
  self.assertLess(4.2/9900+1e-6,.001);self.assertLess(.4,.8)
  # Two logic input leakage endpoints at +/-1uA each; not an intermediate-voltage leakage bound.
  self.assertLess(10100*2e-6,.7)
  # Q loaded by one input; VOH >=VCC-.1 at <=100uA; 3.3V endpoint.
  self.assertGreater(3.3-.1,2);self.assertLess(.1,.8)
  # Output drives retained 10k pulldown and charger input. 3.0V loaded screen only;
  # 3.6–4.5V logic input thresholds not tabulated; no full range claim.
  self.assertLess(3.0/9900+.5e-6,.024);self.assertGreater(2.0,1.1)
  self.assertLess(.1,.66);self.assertGreater(min(corners()),3.28);self.assertGreater(max(corners())*1.03,3.56)
 def test_hold_up_not_solved(self):
  self.assertLess(17.6e-6*(3.28**2-3.11605**2)/(2*.5),20e-6)
 def test_brownout_held_request(self):
  q=False;prev=False
  for valid,req,want in [(1,0,0),(1,1,1),(0,1,0),(1,1,0),(1,1,0),(1,0,0),(1,1,1),(1,0,0)]:
   q,out=step(q,prev,valid,req);self.assertEqual(out,bool(want));prev=req
 def test_exhaustive_discrete_sequences(self):
  # 4^7 traces from known reset state; independently track fresh rising edge since reset.
  count=0
  for seq in product(tuple(product((False,True),repeat=2)),repeat=7):
   q=False;prev=False;armed=False
   for valid,req in seq:
    q,out=step(q,prev,valid,req)
    if not valid:armed=False
    elif not prev and req:armed=True
    self.assertEqual(out,armed and req)
    if not valid or not req:self.assertFalse(out)
    prev=req
   count+=1
  self.assertEqual(count,16384)
 def test_bom_and_placed_pad_mapping(self):
  b=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text());parts={props(p).get('Reference'):p for p in children(b,'footprint')}
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  for r,pins in EXPECTED.items():
   self.assertEqual(pins,{p[1]:one(p,'net')[2] if one(p,'net') else None for p in children(parts[r],'pad')});self.assertEqual(one(parts[r],'layer')[1],'B.Cu');self.assertTrue(rows[r]['candidate_mpn']);self.assertEqual(rows[r]['production_approved'],'NO')
  self.assertEqual(sum(map(len,EXPECTED.values())),35);self.assertFalse(children(b,'segment'));self.assertFalse(children(b,'via'))
  self.assertEqual(rows['U2402']['candidate_mpn'],'74LVC1G74DC,125');self.assertEqual(rows['U2403']['candidate_mpn'],'74LVC1G08GW,125')
 def test_land_geometry(self):
  lib=P/'The1DarkJ_B0_Startup.pretty'
  for name,n,pad_x,ys in [('Nexperia_SOT765-1_DRAFT',8,1.375,[-.8,-.25,.25,.8]),('Nexperia_SOT353-1_DRAFT',5,.975,[-.65,0,.65])]:
   f=parse((lib/(name+'.kicad_mod')).read_text());pads=children(f,'pad');self.assertEqual(len(pads),n)
   self.assertEqual({abs(float(one(p,'at')[1])) for p in pads},{pad_x});self.assertEqual(sorted(float(one(p,'at')[2]) for p in pads if float(one(p,'at')[1])<0),ys)
   self.assertEqual({float(one(p,'size')[1]) for p in pads},{.75});self.assertEqual(one(pads[0],'solder_mask_margin')[1],'0.05')
 def test_preserve_previous_placement_and_pins(self):
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(previous(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']};self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),NEW|{'U2501','R2501','R2502','R2503','R2504','C2501'}|{'U2601','R2601','R2602','C2601','C2602','C2603'}|{'U2701','R2701','C2701'}|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'})
  def pads(t):return {props(p)['Reference']:{x[1]:one(x,'net')[2] if one(x,'net') else None for x in children(p,'pad')} for p in children(parse(t),'footprint')}
  pcb=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';old=after_power003_pads(pads(previous(pcb).decode()));new=pads(pcb.read_text());self.assertEqual({r:old[r] for r in old if r not in {'U2401','R2403'}},{r:new[r] for r in old if r not in {'U2401','R2403'}})
  for f in S.glob('*.kicad_sch'):
   if f.name in (F,'24-ai-aux-discharge-monitor.kicad_sch','25-ai-control-reservoir.kicad_sch','26-ai-control-validity.kicad_sch','27-ai-switched-discharge.kicad_sch','28-ai-discharge-veto.kicad_sch','29-ai-main-retention.kicad_sch'):continue
   before=after_power003_sheet(f.name,previous(f))
   if f.name=='20-ai-holdup-input.kicad_sch':self.assertEqual(before.decode().replace('030 upstream startup guard','031 upstream restart latch'),f.read_text())
   else:self.assertEqual(before,f.read_bytes())
 def test_deterministic_generator(self):
  paths=[x for x in P.rglob('*') if x.is_file() and x.suffix!='.py' and '__pycache__' not in x.parts];before={x:hashlib.sha256(x.read_bytes()).hexdigest() for x in paths};subprocess.run([sys.executable,str(P/'generate_startup.py')],check=True);self.assertEqual(before,{x:hashlib.sha256(x.read_bytes()).hexdigest() for x in paths})
if __name__=='__main__':unittest.main(verbosity=2)
