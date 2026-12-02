"""Unit tests verifying torque_cnc_cli math against ISO 898-1 & DIN 6584 vectors."""

import math
import unittest

from torque_cnc_cli import (
    PROOF_STRESS_MPA,
    chip_thinning_factor,
    compute_cnc_milling,
    compute_engagement_percentage,
    compute_fastener_torque,
    compute_tap_drill,
    convert_torque,
    lookup_hardware,
)


class EngineeringMathTestCase(unittest.TestCase):
    def test_m12_class_10_9_dry_and_oiled_torque(self) -> None:
        dry = compute_fastener_torque(
            diameter_mm=12.0,
            pitch_mm=1.75,
            proof_stress_mpa=PROOF_STRESS_MPA["class-10-9"],
            k_factor=0.20,
            preload_ratio=0.75,
        )
        self.assertTrue(math.isclose(dry["tensile_stress_area_mm2"], 84.266, abs_tol=0.01))
        self.assertTrue(math.isclose(dry["torque_nm"], 125.893, abs_tol=0.05))

        oiled = compute_fastener_torque(
            diameter_mm=12.0,
            pitch_mm=1.75,
            proof_stress_mpa=PROOF_STRESS_MPA["class-10-9"],
            k_factor=0.15,
            preload_ratio=0.75,
        )
        self.assertTrue(math.isclose(oiled["torque_nm"], 94.42, abs_tol=0.05))

    def test_tap_drill_75_percent(self) -> None:
        tap = compute_tap_drill(12.0, 1.75, engagement_pct=75.0)
        self.assertAlmostEqual(tap["tap_drill_mm"], 10.25, places=2)

    def test_radial_chip_thinning_and_cnc_6061(self) -> None:
        self.assertEqual(chip_thinning_factor(5.0, 10.0), 1.0)
        self.assertAlmostEqual(chip_thinning_factor(2.5, 10.0), 1.1547, places=3)
        res = compute_cnc_milling(
            vc_mpm=650.0,
            diameter_mm=10.0,
            flutes=3,
            fz_mm=0.0473,
            ae_mm=2.5,
            ap_mm=15.0,
            kc_mpa=700.0,
        )
        self.assertEqual(res["spindle_rpm"], 20690)
        self.assertEqual(res["feed_rate_mm_min"], 3390)
        self.assertAlmostEqual(res["mrr_cm3_min"], 127.12, places=2)
        self.assertAlmostEqual(res["tangential_force_n"], 136.9, places=1)

    def test_thread_engagement_converter_and_wrench_lookup(self) -> None:
        eng = compute_engagement_percentage(10.0, 1.5, 8.5)
        self.assertAlmostEqual(eng["thread_engagement_pct"], 92.4, places=1)
        self.assertEqual(eng["min_depth_aluminum_mm"], 17.5)

        conv = convert_torque(100.0, "ft-lbs")
        self.assertAlmostEqual(conv["nm"], 135.582, places=2)

        hw = lookup_hardware("M12")
        self.assertEqual(hw["hex_key"], "10.0 mm")
        self.assertEqual(hw["tap_drill"], "10.2 mm")


if __name__ == "__main__":
    unittest.main()
