"""Native KiCad 10.0.8 study checks. Run directly with system Python, not under -O."""
import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from generate_land import FOOTPRINT, NAME, PATH, render

try:
    import pcbnew as pcb
except ImportError:
    pcb = None

# Separate transcription of SOT353-1 (2022), Fig. 2 and 74AUP1G125 Rev 11,
# Table 3. Local coordinates in nm. Candidate net names refer to the B0 study.
PINS = {
    "1": (-975000, -650000, "CAM_CLK_DISABLE"),
    "2": (-975000,       0, "DEC_SCLK"),
    "3": (-975000,  650000, "GND"),
    "4": ( 975000,  650000, "CAM_PCLK"),
    "5": ( 975000, -650000, "3V3_AI_MAIN"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def xy(vector):
    return (vector.x,vector.y)


def check(part, on_board=False):
    origin = xy(part.GetPosition())
    back = part.GetLayer() == pcb.B_Cu
    require(part.GetLayer() in (pcb.F_Cu, pcb.B_Cu), "component must be on an outer layer")
    cu, mask, paste, silk, fab, court = (
        (pcb.B_Cu, pcb.B_Mask, pcb.B_Paste, pcb.B_SilkS, pcb.B_Fab, pcb.B_CrtYd)
        if back else (pcb.F_Cu, pcb.F_Mask, pcb.F_Paste, pcb.F_SilkS, pcb.F_Fab, pcb.F_CrtYd))
    theta = math.radians(part.GetOrientationDegrees())
    c,s = math.cos(theta),math.sin(theta)

    def local(point):
        dx,dy = point.x-origin[0],point.y-origin[1]
        return round(c*dx-s*dy),round((s*dx+c*dy)*(-1 if back else 1))

    def near(actual,expected):
        return all(abs(x-y)<=2 for x,y in zip(actual,expected))

    require(part.GetValue() == ("74AUP1G125GW" if on_board else "74AUP1G125GW,125"), "U304 value")
    require(str(part.GetFPID().GetLibItemName()) == "Nexperia_SOT353-1_74AUP1G125GW_DRAFT", "U304 footprint")
    if on_board:
        require(part.GetReference()=="U304" and str(part.GetFPID().GetLibNickname())=="The1DarkJ_B0_Clock015",
                "board assignment")
    require(part.GetPadCount()==5 and {a.GetNumber() for a in part.Pads()}==set(PINS), "five distinct pin numbers")
    for pad in part.Pads():
        pin = pad.GetNumber()
        x,y,signal = PINS[pin]
        require(near(local(pad.GetPosition()),(x,y)), "position of pin "+pin)
        require((pad.GetOrientationDegrees()-part.GetOrientationDegrees()) % 180 == 0, "pad rotation")
        require(set(pad.GetLayerSet().Seq())=={cu,mask,paste}, "Cu/Mask/Paste layer set")
        require(pad.GetShape(cu)==pcb.PAD_SHAPE_RECT and pad.GetAttribute()==pcb.PAD_ATTRIB_SMD, "rectangular smd")
        require(xy(pad.GetSize())==(750000,400000), "copper land")
        require(pad.GetSolderMaskExpansion(cu)==50000, "mask opening")
        require(xy(pad.GetSolderPasteMargin(cu))==(-50000,-50000), "paste aperture")
        if on_board:
            require(pad.GetNetname()==signal, "net assignment of pin "+pin)
    items=list(part.GraphicalItems())
    ctr=[g for g in items if g.GetLayer()==court]
    require(len(ctr)==1 and ctr[0].GetShape()==pcb.SHAPE_T_RECT and ctr[0].GetWidth()==50000, "courtyard outline")
    ends = [local(ctr[0].GetStart()),local(ctr[0].GetEnd())]
    require(all(near(actual,expected) for actual,expected in zip(
        sorted(ends), [(-1600000,-1350000),(1600000,1350000)])), "courtyard size")
    part.BuildCourtyardCaches()
    require(part.GetCourtyard(cu).OutlineCount()==1, "single closed courtyard")
    mark=[g for g in items if g.GetLayer()==silk]
    require(len(mark)==1 and mark[0].GetShape()==pcb.SHAPE_T_CIRCLE and
            near(local(mark[0].GetStart()),(-975000,-1200000)) and mark[0].GetWidth()==120000 and
            abs(mark[0].GetRadius()-75000)<=2, "pin 1 dot")
    body=[g for g in items if g.GetLayer()==fab]
    ends={local(g.GetStart()) for g in body}|{local(g.GetEnd()) for g in body}
    require(len(body)==5 and len(ends)==5 and
            all(any(near(loc,target) for loc in ends) for target in
                [(-625000,-700000),(-325000,-1000000),(625000,-1000000),(625000,1000000),(-625000,1000000)]),
            "nominal body and pin 1 chamfer")


def sample():
    board=pcb.BOARD()
    part=pcb.FootprintLoad(str(PATH.parent),NAME)
    require(part is not None, "KiCad failed to load U304")
    board.Add(part)
    part.SetPosition(pcb.VECTOR2I(20000000,25000000))
    return board,part


@unittest.skipIf(pcb is None, "Native KiCad Python bindings required")
class LandTests(unittest.TestCase):
    def test_saved_library(self):
        self.assertEqual(render(),PATH.read_bytes())
        board,part=sample()
        check(part)

    def test_project_defaults_cannot_resize_apertures(self):
        board,part=sample()
        rules=board.GetDesignSettings()
        rules.m_SolderMaskExpansion=100000
        rules.m_SolderPasteMargin=33000
        rules.m_SolderPasteMarginRatio=-0.10
        check(part)

    def test_front_back_round_trip(self):
        with TemporaryDirectory() as temp:
            path=str(Path(temp)/"fixture.kicad_pcb")
            for rear in [False,True]:
                for degrees in [0,90,180,270]:
                    with self.subTest(back=rear,degrees=degrees):
                        board,part=sample()
                        if rear:
                            part.Flip(part.GetPosition(),pcb.FLIP_DIRECTION_LEFT_RIGHT)
                        part.SetOrientationDegrees(degrees)
                        check(part)
                        require(pcb.SaveBoard(path,board),"KiCad board save")
                        restored=pcb.LoadBoard(path)
                        saved,=restored.GetFootprints()
                        check(saved)

    def test_negative_controls(self):
        for name,alter in [
            ("pin swap",lambda p: p.FindPadByNumber("1").SetPosition(p.FindPadByNumber("2").GetPosition())),
            ("number collision",lambda p:p.FindPadByNumber("4").SetNumber("5")),
            ("former land",lambda p:p.FindPadByNumber("2").SetSize(pcb.VECTOR2I(1200000,400000))),
            ("mask",lambda p:p.FindPadByNumber("5").SetLocalSolderMaskMargin(25000)),
            ("paste",lambda p:p.FindPadByNumber("5").SetLocalSolderPasteMargin(-25000)),
            ("paste ratio",lambda p:p.FindPadByNumber("5").SetLocalSolderPasteMarginRatio(0.1)),
            ("wrong package",lambda p:p.SetValue("SN74LVC1G125DCKR"))]:
            with self.subTest(case=name):
                board,part=sample()
                alter(part)
                self.assertRaises(ValueError,check,part)


if __name__=="__main__":
    if pcb is None:
        raise SystemExit("Native KiCad Python bindings required")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board",type=Path,help="Additionally inspect an actual U304 board instance")
    opt=parser.parse_args()
    print("Native KiCad",pcb.GetBuildVersion(),FOOTPRINT,flush=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(LandTests))
    if not result.wasSuccessful():
        raise SystemExit(1)
    if opt.board:
        board=pcb.LoadBoard(str(opt.board.resolve()))
        part,=[fp for fp in board.GetFootprints() if fp.GetReference()=="U304"]
        check(part,on_board=True)
        print("U304 placement, numbering, net assignment and apertures match the draft")
    print("Study checks only. No process, circuit or fabrication approval.")
