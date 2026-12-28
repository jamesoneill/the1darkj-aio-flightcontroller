"""Native KiCad controls for the MEMS projection on the routing study."""
import math
import unittest

import pcbnew as k
from gyro_projection import projection
from route_controls import BOARD


def point(x, y):
    return k.VECTOR2I(k.FromMM(x), k.FromMM(y))


class ProjectionTest(unittest.TestCase):
    def setUp(self):
        self.board = k.LoadBoard(str(BOARD))
        self.gyro = self.board.FindFootprintByReference('U102')
        self.buck = self.board.FindFootprintByReference('U320')

    def copper_hits(self, item):
        _, hits, _ = projection(self.board)
        return {layer for layer, name, _ in hits if item.m_Uuid.AsString() in name}

    def track(self, start, end, layer, net):
        item = k.PCB_TRACK(self.board)
        item.SetStart(start)
        item.SetEnd(end)
        item.SetLayer(layer)
        item.SetWidth(k.FromMM(0.2))
        item.SetNetCode(self.board.FindNet(net).GetNetCode())
        self.board.Add(item)
        return item

    def test_candidate_and_original_hold(self):
        self.assertEqual(projection(self.board), (0, [], []))
        for ref in ('C201', 'C202', 'C203'):
            part = self.board.FindFootprintByReference(ref)
            self.board.Remove(part)
            self.assertEqual(projection(self.board)[2], [ref])
            self.board.Add(part)
        self.buck.SetPosition(self.gyro.GetPosition())
        area, hits, _ = projection(self.board)
        self.assertGreater(area, 0)
        self.assertIn(('B.Cu', 'U320.6', 'AI_1V8_SW'), hits)

    def test_real_switch_node_must_stay_outside_gyro(self):
        switch = next(t for t in self.board.GetTracks() if t.GetNetname() == 'AI_1V8_SW')
        switch.SetEnd(self.gyro.GetPosition())
        self.assertEqual(self.copper_hits(switch), {'B.Cu'})

    def test_supply_and_return_islands(self):
        from audit import linked
        def group(ref, pin):
            return linked(self.board, self.board.FindFootprintByReference(ref).FindPadByNumber(pin))
        power = group('U102', '8')
        self.assertTrue({'U102.5', 'U101.1', 'U101.48', 'C201.1', 'C202.1', 'C203.1'} <= power)
        self.assertTrue({'U102.7', 'C201.2', 'C202.2', 'C203.2'} <= group('U102', '6'))
        self.assertTrue({'U320.3', 'R321.2', 'C320.2', 'C321.2', 'C322.2'} <= group('U320', '5'))
        self.assertEqual(group('U320', '6'), {'U320.6', 'L320.1'})
        self.assertEqual(group('U320', '2'), {'U320.2', 'C323.2', 'R320.2', 'R321.1'})

    def test_nominal_bodies_follow_footprint_pose(self):
        self.gyro.SetPosition(point(121, 115))
        self.gyro.SetOrientationDegrees(0)
        self.buck.SetPosition(point(120, 116))
        self.buck.SetOrientationDegrees(0)
        self.assertAlmostEqual(projection(self.board)[0], 1.5625)
        self.gyro.SetOrientationDegrees(90)
        self.assertAlmostEqual(projection(self.board)[0], 1.5)
        self.buck.SetPosition(point(103, 103))
        self.assertEqual(projection(self.board)[0], 0)

    def test_outward_escape_and_center_crossing(self):
        pin = self.gyro.FindPadByNumber('8')
        start = pin.GetPosition()
        outside = self.gyro.GetPosition() + point(2, 0.75)
        stub = self.track(start, outside, k.F_Cu, pin.GetNetname())
        self.assertEqual(self.copper_hits(stub), set())
        center = self.track(outside, self.gyro.GetPosition(), k.F_Cu, pin.GetNetname())
        self.assertEqual(self.copper_hits(center), {'F.Cu'})
        foreign = self.track(start, outside, k.F_Cu, 'GND')
        self.assertEqual(self.copper_hits(foreign), {'F.Cu'})
        inner = self.track(start, outside, k.In3_Cu, pin.GetNetname())
        self.assertEqual(self.copper_hits(inner), {'In3.Cu'})

    def test_rotated_outbound_fanout(self):
        for angle in (-90, 45):
            with self.subTest(angle=angle):
                self.gyro.SetOrientationDegrees(angle)
                pin = self.gyro.FindPadByNumber('8')
                rad = math.radians(angle)
                stub = self.track(pin.GetPosition(),
                                  pin.GetPosition() + point(math.cos(rad), -math.sin(rad)),
                                  k.F_Cu, pin.GetNetname())
                self.assertEqual(self.copper_hits(stub), set())
                self.board.Remove(stub)

    def test_via_and_foreign_copper_graphic(self):
        center = self.gyro.GetPosition()
        via = k.PCB_VIA(self.board)
        via.SetViaType(k.VIATYPE_THROUGH)
        via.SetPosition(center)
        via.SetWidth(k.FromMM(.45))
        via.SetDrill(k.FromMM(.25))
        self.board.Add(via)
        self.assertEqual(len(self.copper_hits(via)), 6)
        graphic = k.PCB_SHAPE(self.board)
        graphic.SetShape(k.SHAPE_T_RECT)
        graphic.SetStart(center - point(.1, .1))
        graphic.SetEnd(center + point(.1, .1))
        graphic.SetWidth(0)
        graphic.SetFilled(True)
        graphic.SetLayer(k.B_Cu)
        self.board.Add(graphic)
        self.assertEqual(self.copper_hits(graphic), {'B.Cu'})
        graphic.SetLayer(k.B_Fab)
        self.assertEqual(self.copper_hits(graphic), set())


if __name__ == '__main__':
    unittest.main()
