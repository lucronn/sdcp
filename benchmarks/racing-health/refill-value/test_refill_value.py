import unittest

from agent import racing_refill_need


class RefillValueTests(unittest.TestCase):
    def test_emergency_credit_is_preserved(self):
        for health in (0., 2/13, .25, .5):
            self.assertEqual(racing_refill_need(health), 1-health)

    def test_full_and_partly_full_tanks(self):
        self.assertEqual(racing_refill_need(1.), 0.)
        self.assertEqual(racing_refill_need(.75), .125)
        self.assertAlmostEqual(racing_refill_need(10/13), 18/169)

    def test_continuity_and_monotonicity(self):
        values = [racing_refill_need(i/1000) for i in range(1001)]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertLess(abs(values[499]-values[501]), .004)
