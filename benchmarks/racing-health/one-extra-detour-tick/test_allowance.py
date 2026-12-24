"""Run with the frozen entrant on PYTHONPATH."""

import unittest
from agent import pictured_detour_allowance, racing_detour_budget


class AllowanceTests(unittest.TestCase):
    def test_only_one_additional_tick(self):
        for base in (0, 0.08, 0.3, 6 / 13, 0.72, 1):
            expected = racing_detour_budget(base)
            for measured in (None, 0, 0.079, 0.3, 6 / 13, 0.49, 0.73, 1):
                extra = (
                    measured is not None and racing_detour_budget(measured) > expected
                )
                with self.subTest(base=base, measured=measured):
                    self.assertEqual(
                        pictured_detour_allowance(base, measured), expected + int(extra)
                    )

    def test_previous_reductions_and_increase(self):
        self.assertEqual(pictured_detour_allowance(7 / 13, 0.490825), 18)
        self.assertEqual(pictured_detour_allowance(6 / 13, 0.491742), 16)


if __name__ == "__main__":
    unittest.main()
