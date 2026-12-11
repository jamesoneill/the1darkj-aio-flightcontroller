"""Static cross-sheet and actual placed-pad verification; not KiCad ERC/DRC."""
import csv, json, sys, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]; I=R/'integrated'; O=R/'hardware/rev-b0'
sys.path.insert(0,str(I)); from sexpr_audit import parse,children,one,pt
from pin_connect_audit import pincoord
SHEETS=['primary011/16-ai-main-supply','holdup018/20-ai-holdup-input','brownout019/21-ai-battery-monitor','aon013/17-ai-aon-supply']
def props(n): return {p[1]:p[2] for p in children(n,'property')}
def graph(sheet):
 d=parse(sheet.read_text()); out={}; defs={s[1]:s for s in children(one(d,'lib_symbols'),'symbol')}
 labels={pt(one(l,'at')):(l[1] if l[0]=='global_label' else '/'+sheet.stem+'/'+l[1]) for k in ('label','global_label') for l in children(d,k)}
 edges=[tuple(pt(p) for p in children(one(w,'pts'),'xy')) for w in children(d,'wire')]; nc={pt(one(x,'at')) for x in children(d,'no_connect')}
 for sym in children(d,'symbol'):
  ref=props(sym)['Reference']; out[ref]={}
  for sub in children(defs[one(sym,'lib_id')[1]],'symbol'):
   for p in children(sub,'pin'):
    q=pincoord(p,tuple(map(float,one(sym,'at')[1:]))); ns=[b if a==q else a for a,b in edges if q in (a,b)]
    if q in nc: assert not ns; net=None
    else: assert len(ns)==1,(ref,q,ns); net=labels[ns[0]]
    out[ref][one(p,'number')[1]]=net
 return out
class InputComposition(unittest.TestCase):
 def setUp(self):
  self.g={}; self.names=[]
  for f in SHEETS:
   name=Path(f).name; self.names.append(name+'.kicad_sch'); g=graph(O/'sheets'/(name+'.kicad_sch'))
   self.assertEqual(g,graph(I/'revb0'/(f+'.kicad_sch')))
   self.assertFalse(set(self.g)&set(g));self.g.update(g)
 def test_reservoir_chain(self):
  g=self.g
  self.assertEqual(g['U2201']['1'],'VBAT');self.assertEqual(g['U2201']['6'],g['U2001']['1']);self.assertEqual(g['U2001']['6'],'AI_PRIMARY_VIN')
  for r,p in [('U1601','10'),('U1601','2'),('C1601','1'),('U2101','6'),('U2101','3')]:self.assertEqual(g[r][p],'AI_PRIMARY_VIN')
  self.assertEqual(g['U1601']['6'],'3V3_AI_MAIN')
  self.assertEqual(g['R1604'],{'1':'AI_MAIN_EN','2':'GND'})
  self.assertEqual(g['U1601']['1'],'AI_MAIN_EN')
 def test_no_control_or_pilot_connections_added(self):
  nets={n for pins in self.g.values() for n in pins.values()}
  self.assertFalse(nets & {'+3V3_FC','+3V3_ELRS','3V3_VIDEO','+5V_VIDEO','VIDEO_EN','AI_UART_ISO_EN','AI_AUX_ENABLE_FROM_SEQUENCER'})
  labels={}
  for f in (O/'sheets').glob('*.kicad_sch'):
   labels[f.name]=[l[1] for l in children(parse(f.read_text()),'global_label')]
  self.assertEqual([f for f,v in labels.items() if 'AI_MAIN_EN' in v],['16-ai-main-supply.kicad_sch'])
  self.assertEqual([f for f,v in labels.items() if 'AI_BATTERY_OK_RAW' in v],['21-ai-battery-monitor.kicad_sch'])
 def test_reservoir_default_off(self):
  g=self.g; self.assertEqual(g['U2201']['3'],'AI_RESERVOIR_EN'); self.assertEqual(g['R2202'],{'1':'AI_RESERVOIR_EN','2':'GND'})
  owners=[f.name for f in (O/'sheets').glob('*.kicad_sch') if 'AI_RESERVOIR_EN' in [l[1] for l in children(parse(f.read_text()),'global_label')]]
  self.assertEqual(set(owners),{'20-ai-holdup-input.kicad_sch','23-ai-startup-permission.kicad_sch'})
 def test_root_child_instances(self):
  d=parse((O/'the1darkj-whoop-aio.kicad_sch').read_text());root=one(d,'uuid')[1]; sheets=children(d,'sheet'); self.assertEqual(len(sheets),30)
  for s in sheets:
   f=props(s)['Sheetfile']; uid=one(s,'uuid')[1];d2=parse((O/f).read_text())
   for inst in children(d2,'symbol'):
    path=one(one(one(inst,'instances'),'project'),'path');self.assertEqual(path[1],'/'+root+'/'+uid)
 def test_bom_and_pad_nets(self):
  d=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text()); footprints={props(x)['Reference']:x for x in children(d,'footprint') if 'Reference' in props(x)}
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f: rows={r['reference']:r for r in csv.DictReader(f)}
  self.assertEqual(len(self.g),28)
  for r,pins in self.g.items():
   self.assertTrue(r in footprints,r);self.assertEqual(rows[r]['production_approved'],'NO');self.assertTrue(rows[r]['candidate_mpn']);self.assertTrue(rows[r]['footprint_path'])
   pads={p[1]:one(p,'net')[2] if one(p,'net') else None for p in children(footprints[r],'pad') if p[1]};self.assertEqual(pins,pads,(r,pins,pads))
  self.assertEqual(sum(len(x) for x in self.g.values()),78)
  self.assertEqual(len(children(d,'segment')),0);self.assertEqual(len(children(d,'via')),0)
 def test_limit_mismatch(self):
  # Same hypothetical load and efficiency as milestone 017; not measured.
  demand=3.3076923077*.5/(2.8*.85)
  self.assertGreater(demand,.565);self.assertAlmostEqual(demand,.695,places=3)
  self.assertAlmostEqual(.475*2.8*.85/3.3076923077,.3418,places=3)
 def test_partial_placement(self):
  d=json.loads((R/'validation/b0-placement-study.json').read_text());self.assertEqual(d['placed_electrical_footprints'],158); self.assertEqual(d['all_on_board_symbols'],sum(r['on_board']=='1' for r in csv.DictReader((R/'manufacturing/b0-component-inventory-DRAFT.csv').open()))); self.assertEqual(d['native_eda_validation'],'NOT RUN');self.assertEqual(d['skipped'],[])
if __name__=='__main__':unittest.main(verbosity=2)
