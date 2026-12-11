#!/usr/bin/env python3
"""Verifiable Rev B0 STM32N657 ball-map checks; not native ERC/DRC."""
import sys,unittest,re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'integrated'))
from n657_bga_data import BALLS,NETS,FUNC
from sexpr_audit import parse, children,one,audit as geom_audit
from pin_connect_audit import audit as pin_audit

AI=ROOT/'integrated/revb0/13-ai-n657-bga.kicad_sch'
FP=ROOT/'integrated/the1darkj-RevB0-AI.pretty/STM32N657Z0H3Q_VFBGA142_DRAFT.kicad_mod'
HIER=ROOT/'integrated/the1darkj-whoop-aio-b0.kicad_sch'
STUDY=ROOT/'mechanical/DRAFT-rev-b0-bga-placement-study.kicad_pcb'

class STM32N657PinProof(unittest.TestCase):
    def test_142_unique_balls(self):
        self.assertEqual(142,len(BALLS));self.assertEqual(142,len(set(BALLS)))
        self.assertEqual({'A4','C3'},{k for k,v in BALLS.items() if v=='NC'})

    def test_camera_one_to_one_and_separate_from_quad_flash(self):
        f=[(k,v[0],v[1]) for k,v in FUNC.items()]
        self.assertEqual(21,len(f));self.assertEqual(21,len({k for k,_,_ in f}));self.assertEqual(21,len({v for _,_,v in f}))
        self.assertEqual({f'CAM_D{i}' for i in range(8)}, {v for _,_,v in f if re.fullmatch('CAM_D[0-7]',v)})
        self.assertEqual({f'FLASH_IO{i}' for i in range(4)}, {v for _,_,v in f if re.fullmatch('FLASH_IO[0-3]',v)})
        cam_ball={k for k,_,v in f if v.startswith('CAM_')};nor_ball={k for k,_,v in f if v.startswith('FLASH_')}
        self.assertFalse(cam_ball&nor_ball)

    def test_critical_power_nets_are_explicit(self):
        self.assertEqual('3V3_AI_AUX',NETS['K12']);self.assertEqual('3V3_AI_AUX',NETS['L12'])
        self.assertEqual('1V8_AI_AON',NETS['E4'])
        self.assertEqual('AI_CORE',NETS['M5'])
        self.assertEqual('AI_SMPS_SW',NETS['H1'])
        # Unused CSI supplies follow AN5967 Rev 7 section 3.4/Table 5.
        self.assertEqual('GND',NETS['P8']);self.assertEqual('GND',NETS['R7'])
        for ball in ('P4','P5','P6','P7','R4','R5','R6'):
            self.assertIsNone(NETS[ball])
        self.assertEqual('1V8_AI_AON',NETS['A1'])

    def test_smps_high_current_and_filtered_pmu_are_distinct(self):
        self.assertEqual('AI_1V8_PMU_FILTERED', NETS['F1'])
        for ball in ('J1','J2','J3'):
            self.assertEqual('AI_1V8_SMPS_INPUT', NETS[ball])
        import csv
        with (AI.parent/'13-ai-bom-addendum.csv').open() as f:
            rows={r['ref']:r for r in csv.DictReader(f)}
        self.assertIn('1uH', rows['L1301']['value'])
        self.assertTrue(all(f'C{i}' in rows for i in range(1322,1334)))

    def test_generated_schematic_symbol_pins_match_ball_map(self):
        d=parse(AI.read_text());lib=one(d,'lib_symbols')
        chip=[s for s in children(lib,'symbol') if s[1]=='the1darkj-RevB0-AI:STM32N657Z0H3Q']
        self.assertEqual(1,len(chip));sub=children(chip[0],'symbol')
        pins=[p for s in sub for p in children(s,'pin')]
        pinmap={one(p,'number')[1]:one(p,'name')[1] for p in pins}
        self.assertEqual(BALLS,pinmap)
        inst=[s for s in children(d,'symbol') if one(s,'lib_id')[1].endswith(':STM32N657Z0H3Q')]
        self.assertEqual(1,len(inst));self.assertEqual(142,len(children(inst[0],'pin')))

    def test_geometry_no_shared_wire_collisions_or_open_pins(self):
        geo=geom_audit(AI);pins=pin_audit(AI)
        self.assertEqual({},geo['copper_short_conflicts']);self.assertEqual(0,geo['labels_not_on_wires'])
        self.assertEqual(0,pins['unconnected_pin_count']);self.assertEqual([],pins['unknown_symbols'])
        self.assertEqual(216,pins['pin_total']) # 142 chip + 37 two-pin passives

    def test_boot0_has_a_physical_default_low_bias(self):
        from pin_connect_audit import pincoord, on
        from sexpr_audit import pt
        d=parse(AI.read_text())
        resistor=next(s for s in children(d,'symbol')
                      if any(p[1:3]==['Reference','R1301'] for p in children(s,'property')))
        self.assertEqual(['on_board','yes'],one(resistor,'on_board'))
        self.assertEqual(['in_bom','yes'],one(resistor,'in_bom'))
        self.assertEqual('10k 1% / BOOT0 default low',
                         next(p[2] for p in children(resistor,'property') if p[1]=='Value'))
        symbol=next(s for s in children(one(d,'lib_symbols'),'symbol')
                    if s[1]==one(resistor,'lib_id')[1])
        at=one(resistor,'at');pos=tuple(float(v) for v in at[1:4])
        wires=[tuple(pt(x) for x in children(one(w,'pts'),'xy')) for w in children(d,'wire')]
        labels={pt(one(l,'at')):l[1] for l in children(d,'global_label')}
        connections={}
        for sub in children(symbol,'symbol'):
            for pin in children(sub,'pin'):
                q=pincoord(pin,pos)
                endpoints=[end for a,b in wires if on(q,a,b) for end in (a,b)]
                connections[one(pin,'number')[1]]={labels[e] for e in endpoints if e in labels}
        self.assertEqual({'1':{'AI_BOOT0'},'2':{'GND'}},connections)

    def test_smps_equivalent_pads_keep_one_checked_driver(self):
        d=parse(AI.read_text())
        chip=next(s for s in children(one(d,'lib_symbols'),'symbol')
                  if s[1]=='the1darkj-RevB0-AI:STM32N657Z0H3Q')
        types={one(p,'number')[1]:p[1] for s in children(chip,'symbol') for p in children(s,'pin')}
        self.assertEqual('power_out',types['H1'])
        self.assertEqual('passive',types['H2']);self.assertEqual('passive',types['H3'])
        self.assertTrue(all(NETS[b]=='AI_SMPS_SW' for b in ('H1','H2','H3')))

    def test_footprint_142_pads_and_unique_positions(self):
        d=parse(FP.read_text())
        pads=children(d,'pad')
        self.assertEqual(142,len(pads));self.assertEqual(set(BALLS),{p[1] for p in pads})
        pts=[]
        for pad in pads:
            at=one(pad,'at');pts.append((float(at[1]),float(at[2])))
        self.assertEqual(142,len(set(pts)))
        self.assertEqual({-3.5,3.5},{min(p[0] for p in pts),max(p[0] for p in pts)})
        self.assertEqual({-3.5,3.5},{min(p[1] for p in pts),max(p[1] for p in pts)})

    def test_hierarchy_and_study_not_manufacturable(self):
        root=parse(HIER.read_text());sheet_files=[one(s,'property')[2] for s in children(root,'sheet')]
        self.assertEqual(13,len(sheet_files))
        self.assertIn('revb0/13-ai-n657-bga.kicad_sch',HIER.read_text())
        study=parse(STUDY.read_text());placed=children(study,'footprint');self.assertEqual(5,len(placed))
        self.assertEqual([],children(study,'segment'))
        self.assertEqual([],children(study,'via'))
        self.assertIn('NOT FOR FABRICATION',STUDY.read_text())

if __name__=='__main__':unittest.main()
