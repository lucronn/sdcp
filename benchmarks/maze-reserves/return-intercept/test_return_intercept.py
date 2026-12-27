"""A lone flower repeats its turns after a restart on the same pictured room."""
from types import SimpleNamespace
import unittest

from agent import LastFlower


class LastFlowerTests(unittest.TestCase):
    def setUp(self):
        self.chase = LastFlower()
        self.obs = SimpleNamespace(frame=0, elapsed_s=0, info=dict(fps=20, grid_frames=4, remaining_s=30))
        self.room = list("." * 600)
        self.room[404] = ">"
        self.hud = dict(floor=1, nutrients=3, battery=40, score=3)

    def move(self, pos, flower, charge, proposed="ArrowUp"):
        self.obs.frame += 8
        self.obs.elapsed_s = self.obs.frame / 20
        cells = self.room.copy()
        cells[pos] = "@"
        if flower is not None:
            cells[flower] = "f"
        self.hud["battery"] = charge
        return self.chase.choose(cells, self.hud, proposed, self.obs)

    def record(self, *, harvest=33):
        positions = [312, 282, 252, 251, 281, 311, 341, 371, 372, 402, 403, 373, 343, 313, 312, 311, 310, 280]
        flowers = [247, 217, 218, 248, 278, 308, 278, 279, 309, 308, 309, 310, 280, 310, 280, 279, 249, 250]
        directions = "UULDDDDRDRUUULLLUU"
        for turn, (pos, flower, key) in enumerate(zip(positions, flowers, directions, strict=True)):
            arrow = {"U":"ArrowUp", "D":"ArrowDown", "L":"ArrowLeft", "R":"ArrowRight"}[key]
            self.assertIsNone(self.move(pos, flower, 40 - turn, arrow))
        self.hud.update(nutrients=4, score=4)
        self.assertIsNone(self.move(280, None, harvest, "ArrowDown"))
        self.hud.update(nutrients=3, score=3)
        self.chase.retry()

    def start(self):
        self.record()
        self.assertIsNone(self.move(312, 247, 40))

    def test_one_arrow_per_matching_picture(self):
        self.start()
        self.assertEqual(self.move(282, 217, 39), "ArrowLeft")
        self.assertEqual(self.move(281, 218, 38), "ArrowLeft")
        self.assertEqual(self.move(280, 248, 37), "ArrowLeft")
        self.assertIsNone(self.move(279, 278, 36, "ArrowLeft"))
        self.assertFalse(self.chase.expected)

    def test_unconfirmed_harvest_does_not_become_a_route(self):
        self.record(harvest=32)
        self.assertIsNone(self.chase.prior)

    def test_wrong_turn_or_missing_prefix(self):
        self.record()
        self.assertIsNone(self.move(282, 217, 39))
        self.chase.retry()
        self.move(312, 247, 40)
        self.assertIsNone(self.move(282, 246, 39))

    def test_terrain_or_supply_change(self):
        self.start()
        self.room[280] = "b"
        self.assertIsNone(self.move(282, 217, 39))

    def test_approach_ends_when_the_flower_turns_away(self):
        self.start()
        self.assertEqual(self.move(282, 217, 39), "ArrowLeft")
        self.assertIsNone(self.move(281, 216, 38))
        self.assertFalse(self.chase.expected)

    def test_debit_must_match(self):
        self.start()
        self.assertEqual(self.move(282, 217, 39), "ArrowLeft")
        self.assertIsNone(self.move(281, 218, 37))
        self.assertFalse(self.chase.expected)

    def test_time_must_cover_the_exit(self):
        self.start()
        self.obs.info["remaining_s"] = 1
        self.assertIsNone(self.move(282, 217, 39))

    def test_bad_receipt_ends_the_approach(self):
        self.start()
        self.assertEqual(self.move(282, 217, 39), "ArrowLeft")
        self.chase.frame = self.obs.frame
        self.obs.frame += 4
        t = self.obs.frame
        self.obs.elapsed_s = t / 20
        self.obs.last_action = dict(tool="press_key", frame=t, run_frame=t-3, received_frame=t-3, ok=True)
        self.assertTrue(self.chase.delivered(self.obs, "ArrowLeft"))
        self.obs.frame += 4
        self.obs.elapsed_s = self.obs.frame / 20
        self.obs.last_action.update(tool="skip", frame=t+4, run_frame=t+1, received_frame=t+1, dropped=True)
        self.assertFalse(self.chase.delivered(self.obs, None))
        self.assertFalse(self.chase.expected)
