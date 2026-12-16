from frame import *
import unittest
from tempfile import TemporaryDirectory

class Geometry(unittest.TestCase):
    def setUp(self):
        self.b=extract(BOARD)

    def test_studio(self):
        m=trial(self.b)
        self.assertAlmostEqual(m['board_to_prop'],10.95)
        self.assertAlmostEqual(m['board_to_guard'],8.70)
        self.assertEqual(len(m['beams']),8)
        self.assertEqual(self.b['front_offset_deg'],45)
        self.assertTrue(all(v>0 for v in m['radial_budget_over_courtyards'].values()))
        self.assertFalse(m['release'])

    def test_contact(self):
        self.assertLess(trial(self.b,80)['board_to_guard'],0)
        self.assertAlmostEqual(trial(self.b,82.6)['board_to_guard'],0)
        self.assertGreater(trial(self.b,83)['board_to_guard'],0)
        self.assertLess(trial(self.b,83,gap=2)['board_to_guard'],0)

    def test_bad_dimensions(self):
        for v in (-1,float('nan'),float('inf'),0):
            with self.assertRaises(ValueError):trial(self.b,wall=v)

    def test_corruption(self):
        with TemporaryDirectory() as tmp:
            file=Path(tmp)/'board'
            for before,after in [('(end 102 100)','(end 103 100)'),('(drill 3.0)','(drill 2.0)'),
                ('(at 107.25 107.25)','(at 107.5 107.25)'),('"Reference" "U504"','"Reference" "missing"')]:
                file.write_text(BOARD.read_text().replace(before,after,1))
                with self.assertRaises(ValueError):extract(file)

    def test_courtyard_stroke_can_consume_aperture_margin(self):
        # Move only a fixture's ToF courtyard near the aperture. Its raw vertices
        # fit, but its declared stroke envelope does not. No real board is moved.
        source=BOARD.read_text()
        self.assertEqual(source.count('(at 120 131.3)'),1)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'near-aperture.kicad_pcb'
            path.write_text(source.replace('(at 120 131.3)','(at 120 133.4)'))
            model=trial(extract(path))
        self.assertGreater(model['central_clear_radius']-math.hypot(2.7,13.4+1.5),0)
        self.assertLess(model['radial_budget_over_courtyards']['U504'],0)

    def test_explicit_supported_courtyard_required(self):
        for width in ('0','-0.05','nan','inf'):
            fp=parse('(footprint "test" (fp_rect (start -1 -2) (end 1 2) '
                     '(stroke (width '+width+') (type solid)) (layer "B.CrtYd")))')
            with self.assertRaisesRegex(ValueError,'positive'):optical_extent(fp)
        fp=parse('(footprint "test" (fp_circle (center 0 0) (end 1 0) '
                 '(stroke (width 0.05) (type solid)) (layer "B.CrtYd")))')
        with self.assertRaisesRegex(ValueError,'unsupported'):optical_extent(fp)

    def test_new_silks_and_text_position(self):
        old='(xy 120 105.8) (xy 122.6 109.4) (xy 121.1 109.4) (xy 121.1 112.8) (xy 118.9 112.8) (xy 118.9 109.4) (xy 117.4 109.4)'
        new='(xy 101.9 101.9) (xy 104 102.35) (xy 103.48 102.87) (xy 104.45 103.84) (xy 103.84 104.45) (xy 102.87 103.48) (xy 102.35 104)'
        source=BOARD.read_text()
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'study'
            path.write_text(source.replace(old,new))
            both=extract(path)
            self.assertEqual([v['offset_deg'] for v in both['arrows']],[0,0])
            path.write_text(source.replace(old,new).replace('(at 120 104 0)','(at 107.6 102.75 0)'))
            self.assertEqual(extract(path)['arrows'],both['arrows'])
            path.write_text(source.replace(old,new,1))
            with self.assertRaisesRegex(ValueError,'opposing'):extract(path)
            path.write_text(source.replace(old,new).replace('(xy 104 102.35)','(xy 105 102.35)',1))
            with self.assertRaisesRegex(ValueError,'malformed'):extract(path)

    def test_winding_and_angles(self):
        points=[(0,-3),(2,0),(1,0),(1,3),(-1,3),(-1,0),(-2,0)]
        for angle in (-135,-67,0,45,91):
            a=math.radians(angle-45)
            rot=[(math.cos(a)*x-math.sin(a)*y,math.sin(a)*x+math.cos(a)*y) for x,y in points]
            for i in range(7):
                tilted=rot[i:]+rot[:i]
                for order in (tilted,tilted[::-1]):
                    self.assertAlmostEqual(polygon_arrow('F.SilkS',order)['offset_deg'],angle)

    def test_missing_and_deformed_strokes(self):
        parts=['(gr_line (start 0 0) (end '+q+') (layer "F.SilkS"))' for q in ['0 1','1 0','2 2']]
        read=lambda s:artwork(parse('(kicad_pcb '+''.join(s)+')'),48,xy)
        self.assertAlmostEqual(read(parts)[0]['offset_deg'],0)
        with self.assertRaises(ValueError):read(parts[:-1])
        with self.assertRaises(ValueError):read([p.replace('2 2','2 3') for p in parts])
        with self.assertRaises(ValueError):read([p.replace('0 1','1 0') for p in parts])

if __name__=='__main__': unittest.main()
