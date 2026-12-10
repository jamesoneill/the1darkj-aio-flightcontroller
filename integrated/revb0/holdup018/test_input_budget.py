import unittest
from input_budget import screen,output_capacity

class Budget(unittest.TestCase):
    def test_original_no_loss_case(self):
        d=screen(2.8,3.3076923077*.5,.85,0,.475)
        self.assertAlmostEqual(d['total_a'],.69489334,places=6)
        self.assertFalse(d['within_static_limit'])
    def test_energy_balance(self):
        d=screen(2.8,3.3076923077*.5,.85,.365,.475,.05)
        self.assertAlmostEqual(d['converter_vin_v']*(d['total_a']-.05)*.85,3.3076923077*.5)
        self.assertAlmostEqual(d['series_loss_w'],d['total_a']**2*.365)
        self.assertFalse(d['within_static_limit'])
    def test_capacity_matches_limit(self):
        p=output_capacity(2.8,.85,.365,.475,.05)
        d=screen(2.8,p,.85,.365,.475,.05)
        self.assertAlmostEqual(d['total_a'],.475)
    def test_auxiliary_reduces_capacity(self):
        self.assertGreater(output_capacity(2.8,.85,.365,.475),output_capacity(2.8,.85,.365,.475,.1))
    def test_no_solution(self):
        self.assertIsNone(screen(2.8,100,.85,.365,.475))
        self.assertEqual(output_capacity(2.8,.85,.365,.475,.5),0)
    def test_invalid(self):
        for args in [(0,1,.8,.1,.5), (3,1,1.1,.1,.5), (3,1,.8,-.1,.5),(3,1,.8,.1,0),(3,1,.8,.1,.5,-1)]:
            with self.assertRaises(ValueError):screen(*args)
if __name__=='__main__':unittest.main(verbosity=2)
