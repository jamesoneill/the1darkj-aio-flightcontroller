#!/usr/bin/python3
"""Challenge the U1301 screen in memory. No test writes to the board."""
import argparse
from io import StringIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import pcbnew as pcb
from check_land import LIBRARY, NAME, inspect, logical, microvia_geometry


class LandChecks(unittest.TestCase):
    def setUp(self):
        self.fp = pcb.FootprintLoad(str(DIR), NAME)
        self.pad = self.fp.FindPadByNumber('P13')
        inspect(self.fp)

    def test_wrong_location(self):
        self.pad.SetPosition(pcb.VECTOR2I(2500001,3000000))
        with self.assertRaisesRegex(ValueError,'Coordinate P13'):
            inspect(self.fp)

    def test_real_nc_land_missing(self):
        self.fp.FindPadByNumber('C3').SetNumber('D3')
        with self.assertRaisesRegex(ValueError,'Land set'):
            inspect(self.fp)

    def test_ball_substituted_for_land(self):
        self.pad.SetSize(pcb.VECTOR2I(310000,310000))
        with self.assertRaisesRegex(ValueError,'Land diameter P13'):
            inspect(self.fp)

    def test_changed_mask(self):
        self.pad.SetLocalSolderMaskMargin(40000)
        with self.assertRaisesRegex(ValueError,'Mask diameter P13'):
            inspect(self.fp)

    def test_changed_paste(self):
        self.pad.SetLocalSolderPasteMargin(-20000)
        with self.assertRaisesRegex(ValueError,'Paste diameter P13'):
            inspect(self.fp)

    def test_wrong_processor(self):
        self.fp.SetValue('other')
        with self.assertRaisesRegex(ValueError,'identity'):
            inspect(self.fp)

    def test_wrong_ball_name(self):
        with patch.object(Path,'open',return_value=StringIO(
                PIN_MAP.read_text().replace('P13,PA6,','P13,PB5,'))):
            with self.assertRaisesRegex(ValueError,'Name mismatch P13'):
                logical(PIN_MAP)

    def test_wrong_clock_net(self):
        original = pcb.LoadBoard(str(BOARD))
        fp = original.FindFootprintByReference('U1301')
        wanted = logical(PIN_MAP)
        wanted['P13'] = wanted['K3']
        with self.assertRaisesRegex(ValueError,'Wrong net P13'):
            inspect(fp,wanted)

    def test_overlapping_via(self):
        original = pcb.LoadBoard(str(BOARD))
        fp = original.FindFootprintByReference('U1301')
        via = pcb.PCB_VIA(original)
        via.SetViaType(pcb.VIATYPE_MICROVIA)
        via.SetLayerPair(pcb.F_Cu,pcb.In1_Cu)
        via.SetPosition(fp.FindPadByNumber('P13').GetPosition())
        via.SetWidth(300000)
        via.SetDrill(100000)
        original.Add(via)
        with self.assertRaisesRegex(ValueError,'over land or mask opening P13'):
            microvia_geometry(original,list(fp.Pads()),250)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    args = ap.parse_args()
    root = args.root.resolve(strict=True)
    DIR = root/'integrated'/(LIBRARY+'.pretty')
    PIN_MAP = root/'integrated/revb0/13-ai-n657-pinmap.csv'
    BOARD = root/'hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb'
    unittest.main(argv=[sys.argv[0]],verbosity=2)
