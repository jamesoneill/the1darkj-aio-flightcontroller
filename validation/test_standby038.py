import pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'integrated/revb0/retention037'))
from standby_latency_screen import minimum_us, ideal_hold_us
from retention_screen import screen, C_TOL
class Standby038(unittest.TestCase):
    def test_host_driver(self):
        with tempfile.TemporaryDirectory() as d:
            exe=str(pathlib.Path(d)/'standby')
            subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined','firmware/tvp5150_standby.c','firmware/test_tvp5150_standby.c','-o',exe],cwd=ROOT,check=True)
            subprocess.run([exe],check=True)
    def test_latency_exceeds_retention(self):
        self.assertEqual(minimum_us(400000),925)
        self.assertEqual(minimum_us(100000),2950)
        self.assertLess(screen(3.0,2.8,.5)*1e6,minimum_us(400000))
        self.assertAlmostEqual(ideal_hold_us(C_TOL+17.6e-6,3.0,2.8,.5),892.736)
        self.assertLess(ideal_hold_us(C_TOL+17.6e-6,3.0,2.8,.5),minimum_us(400000))
    def test_invalid_clock(self):
        for hz in (0,-1,400001):
            with self.assertRaises(ValueError):minimum_us(hz)
if __name__=='__main__':unittest.main()
