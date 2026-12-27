"""Exercise a wait that is cheaper on the near side of a capped refill."""
from types import SimpleNamespace
import unittest

from agent import CrossingRoutes


class EarlyWaitTests(unittest.TestCase):
    def setUp(self):
        self.cells = list(("#" * 31 + "@..b" + "." * 16 + ">").ljust(600, "#"))
        self.routes = CrossingRoutes()
        self.routes.visit = ((3, "".join(self.cells)), None, 2, 39)
        self.routes.frame = 24
        self.routes.last = self.routes.picture(self.cells), 3, 49
        self.obs = SimpleNamespace(frame=24, elapsed_s=1.2,
            info=dict(fps=20, grid_frames=4, remaining_s=30),
            last_action=dict(ok=True, frame=24, tool="skip", run_frame=21, received_frame=21))

        def step(position, delta=-1, key="ArrowRight"):
            cells = self.cells.copy()
            cells[31] = "."
            if position >= 34:
                cells[34] = "."
            if delta == 10:
                cells[position + 1] = "f"
            cells[position] = "@"
            return frozenset([self.routes.picture(cells)]), key, delta

        self.routes.steps = [step(31, 10)]
        self.suffix = [step(at, 5 if at == 33 else -1) for at in range(31, 46)]
        self.suffix.extend([step(46, -1, "ArrowUp"), step(46, 10)])
        self.suffix.extend(step(at) for at in range(46, 51))
        self.routes.rooms[self.routes.visit[0]] = [tuple(self.routes.steps + self.suffix)]

    def wait(self, target=45):
        return self.routes.wait_before_refill(self.cells, "ArrowRight", target, self.obs)

    def test_one_step_before_the_cap_saves_one_charge_on_the_same_costs(self):
        self.assertEqual(self.routes.priced(self.suffix, 49), 41)
        shifted = self.suffix[:15] + self.suffix[16:]
        self.assertEqual(self.routes.priced(shifted, 48), 42)
        self.assertEqual(self.wait(), "ArrowUp")
        self.assertIsNone(self.routes.key())
        self.routes.steps.append(self.suffix[15])
        self.assertIsNone(self.wait())

    def test_route_with_no_overflow_or_later_wait_is_ignored(self):
        self.assertFalse(self.routes.saves_wait(self.suffix, 46, 45))
        self.assertFalse(self.routes.saves_wait(self.suffix[3:], 49, 45))
        self.assertFalse(self.routes.saves_wait(self.suffix[:15] + self.suffix[16:], 49, 45))
        self.assertFalse(self.routes.saves_wait(self.suffix[:16], 49, 45))

    def test_target_must_be_known_and_unmet(self):
        self.assertIsNone(self.wait(None))
        self.assertIsNone(self.wait(41))
        self.routes.follow = tuple(self.suffix)
        self.assertIsNone(self.wait())

    def test_picture_and_history_must_match(self):
        self.cells[32] = "f"
        self.assertIsNone(self.wait())
        self.cells[32] = "."
        self.routes.last = self.routes.last[0], 3, 48
        self.assertIsNone(self.wait())
        self.routes.last = self.routes.last[0], 3, 49
        self.routes.steps.insert(0, self.suffix[1])
        self.assertIsNone(self.wait())

    def test_incomplete_delivery_and_short_clocks_are_rejected(self):
        self.obs.info["remaining_s"] = 8.9
        self.assertIsNone(self.wait())
        self.obs.info["remaining_s"] = 9.0
        self.assertEqual(self.wait(), "ArrowUp")
        self.obs.last_action["run_frame"] = 20
        self.assertIsNone(self.wait())
        self.obs.last_action["run_frame"] = 21
        self.obs.last_action["refused"] = True
        self.assertIsNone(self.wait())

    def test_observation_gap_discards_the_prefix(self):
        self.obs.frame += 8
        self.routes.observe(self.routes.visit, self.cells, {}, self.obs, True, 45)
        self.assertIsNone(self.wait())
