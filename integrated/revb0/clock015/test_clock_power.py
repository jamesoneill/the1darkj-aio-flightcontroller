"""Independent numerical controls for the open drain screen. No target actions."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
import clock_power as c


class ClockScreen(TestCase):
    def test_rc_independent_discrete_solution(self):
        # Explicit Euler integration in volts, ns, kOhm, pF. Check both
        # thresholds independently from the exponential model.
        for gate, volts, r, extra, leak in [(c.AUP, 3., 10.1, 10., True),
                                             (c.AUP, 3.3, 10., 0., False),
                                             (c.TI, 3.3, 10., 0., False)]:
            result = c.release(gate, volts, r, extra, leak)
            load = gate.cin_pf + 5. + extra
            current_ma = (5. + gate.ii_ua) / 1000 if leak else 0.
            v = t = 0.
            low = None
            while v < 2. and t < 1000:
                if low is None and v >= gate.vil:
                    low = t
                v += .01 * ((volts-v)/r-current_ma)/load
                t += .01
            self.assertLess(t, 1000)
            self.assertAlmostEqual(t, result["release_ns"], delta=.02)
            self.assertAlmostEqual((t-low)/(2.-gate.vil), result["average_ns_v"], delta=.02)

    def test_nominal_and_added_load(self):
        self.assertFalse(c.release(c.TI)["slew_screen"])
        self.assertTrue(c.release(c.AUP)["slew_screen"])
        good = c.release(c.AUP, 3., 10.1, 10., True)
        bad = c.release(c.AUP, 3., 10.1, 15., True)
        self.assertTrue(good["slew_screen"])
        self.assertFalse(bad["slew_screen"])
        self.assertLess(bad["average_ns_v"], c.AUP.limit_ns_v)
        self.assertAlmostEqual(good["cap_at_slew_limit_pf"], 18.652, places=3)
        self.assertFalse(c.release(c.AUP, 3., 200., 10., True)["reaches_high"])

    def test_warm_reset_and_stuck_sink(self):
        self.assertIsNone(c.strap(3., 10., 15., 95.))
        self.assertAlmostEqual(c.strap(3., 10., 15., 0.), 175.68, delta=.01)
        self.assertGreater(c.strap(3., 10., 15., 5.), c.strap(3., 10., 15., 0.))
        self.assertAlmostEqual(c.scenario(15, 1.8, 6.1, 7.4)["conditional_release_to_strap_ns"],
                               374.54, delta=.01)

    def test_reset_sequence(self):
        self.assertIn("unbounded", c.reset_window(1e12, False, True))
        self.assertIn("outside", c.reset_window(1e12, True, False))
        for t, state in [(150., "OE can still be low"), (185., "output release"),
                         (350., "discharge"), (400., "conditional low")]:
            self.assertIn(state, c.reset_window(t, True, True))
        self.assertIn("discharge", c.reset_window(400., True, True, 30))
        with self.assertRaises(ValueError):
            c.reset_window(30., True, True, 7)

    def test_clock_edge_bounds(self):
        zero = c.timing(1.8, 6.1)
        self.assertAlmostEqual(zero["rising_setup_margin_ns"], 5.2)
        self.assertAlmostEqual(zero["rising_hold_margin_ns"], 6.3)
        self.assertAlmostEqual(zero["falling_old_data_hold_margin_ns"], -7.1)
        self.assertLess(c.timing(1.8, 6.1, 5.3)["rising_setup_margin_ns"], 0)
        self.assertLess(c.timing(1.8, 6.1, 6.4)["rising_hold_margin_ns"], 0)

    def test_cross_domain(self):
        same = c.domains(3.3, 3.3)
        self.assertAlmostEqual(same["aux_to_main_headroom_v"], .3)
        extremes = c.domains(3., 3.6)
        self.assertAlmostEqual(extremes["aux_to_main_headroom_v"], -.3)
        self.assertAlmostEqual(extremes["aup_sclk_low_margin_v"], .108)
        self.assertAlmostEqual(extremes["ti_sclk_low_margin_v"], .008)
        self.assertAlmostEqual(c.domains(3.6, 3.)["sclk_high_margin_v"], .4)
        self.assertIn("backfeed", c.domains(0., 3.3))
        self.assertIn("disable", c.domains(3.3, 0.))
        self.assertIn("Ramp", c.domains(3.3, 1.5))

    def test_bad_domains_and_loads(self):
        for val in [0, -1, float('nan'), float('inf')]:
            for f, args in [(c.release, (c.AUP, val)), (c.release, (c.AUP, 3., val)),
                            (c.strap, (3., 10., val, 0.)), (c.timing, (val, 3.))]:
                with self.assertRaises(ValueError):
                    f(*args)
        with self.assertRaises(ValueError):
            c.release(c.AUP, 3., 10., -.1)
        with self.assertRaises(ValueError):
            c.timing(2., 1.)
        with self.assertRaises(ValueError):
            c.domains(-1., 3.)

    def test_permit_and_tap(self):
        data = c.report()
        for field in ("hardware_approval","power_off_isolation_proven","timing_qualified"):
            self.assertIs(data[field],False)
        self.assertEqual(len(data['rail_states']), 25)
        self.assertAlmostEqual(data["r307_budget_ua"]["2.3"], 8.5)
        self.assertTrue(all(not row["qualified"] for row in data["aup_outputs"]))

    def test_pinmap_mutations(self):
        # Self-contained minimal fixture. Run clock_power.py on the real
        # reviewed CSV independently from this structural regression.
        rows = [(b, gpio, net, func) for b, gpio, net, func, _ in c.PINS]
        rows += [(b, gpio, '3V3_AI_'+rail, '') for b,(gpio,rail) in c.SUPPLIES.items()]
        rows += [(str(n), '', '', '') for n in range(142-len(rows))]
        with TemporaryDirectory() as d:
            p = Path(d)/'pins.csv'
            def write(data):
                with p.open('w', newline='') as f:
                    w = csv.writer(f)
                    w.writerow(["ball","physical_pin_name","schematic_net","selected_alt_function"])
                    w.writerows(data)
            write(rows)
            mapping = {q["pad"]:q for q in c.audit(p)["mapping"]}
            self.assertEqual(mapping["PN9"]["required_af"],10)
            self.assertEqual(mapping["PC8"]["bank"],"VDDIO4")
            self.assertIsNone(mapping["PF5"]["required_af"])
            self.assertEqual(mapping["PA6"]["required_af"],9)
            self.assertEqual(len(mapping),17)
            for i, row in enumerate(rows[:len(c.PINS)+len(c.SUPPLIES)]):
                write(rows[:i]+[(row[0],row[1],'incorrect',row[3])]+rows[i+1:])
                with self.assertRaises(ValueError):
                    c.audit(p)
            for repl in [rows[0],("EXTRA","PX1","CAM_PCLK","GPIO_OD")]:
                write(rows[:-1]+[repl])
                with self.assertRaises(ValueError):
                    c.audit(p)


if __name__ == "__main__":
    main()
