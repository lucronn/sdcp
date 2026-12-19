import unittest
from types import SimpleNamespace

import numpy as np

from growing_trail import Grid, SKIP, TrailPlayer, route, trail_keys


class TrailTests(unittest.TestCase):
    def test_controls_bind_only_to_a_trail_with_food_and_documented_directions(self):
        goal = "Collect fruit to grow a moving chain. You do not wrap at a wall."
        self.assertIsNone(trail_keys("Use the mouse to turn", goal))
        self.assertIsNone(
            trail_keys("Use the arrow keys to turn", "Collect food in a dungeon.")
        )
        binding = trail_keys("Steer using WASD", goal)
        self.assertEqual(binding, (("d", "s", "a", "w"), False))
        self.assertTrue(
            trail_keys(
                "Turn using the arrow keys", goal.replace("do not wrap", "wrap")
            )[1]
        )

    def test_route_uses_open_neighbors_and_only_wraps_when_the_rules_allow_it(self):
        body = {(1, 2), (2, 2)}
        self.assertEqual(route((1, 2), 2, body, (4, 2), (5, 5), True), 2)
        self.assertIn(route((1, 2), 2, body, (4, 2), (5, 5), False), (1, 3))
        self.assertIsNone(
            route(
                (1, 1),
                0,
                {(1, 1), (0, 1), (1, 0), (1, 2), (2, 1)},
                (3, 1),
                (4, 4),
                False,
            )
        )

    def test_head_needs_one_new_cell_and_the_target_must_be_unique(self):
        player = TrailPlayer(("right", "down", "left", "up"), False)
        xs = np.arange(8, 64, 8)
        ys = np.arange(8, 48, 8)
        player.grid = Grid(
            xs, ys, (1, 1, 62, 46), np.array([190] * 3), np.array([12] * 3), (48, 64)
        )

        def picture(body, food):
            rgb = np.full((48, 64, 3), 12, dtype=np.uint8)
            rgb[[1, 46], 1:63] = rgb[1:47, [1, 62]] = 190
            for cells, color in ((body, (116, 179, 35)), (food, (63, 35, 214))):
                for x, y in cells:
                    rgb[ys[y], xs[x]] = color
            return rgb

        def no_calibration(_):
            raise AssertionError("The same visible border should retain its grid")

        food = {(5, 3)}
        player.observe(picture({(1, 1), (2, 1), (3, 1)}, food), no_calibration, 0.0)
        self.assertIsNone(player.head)
        player.observe(picture({(2, 1), (3, 1), (4, 1)}, food), no_calibration, 0.2)
        self.assertEqual(
            (player.head, player.heading, player.food), ((4, 1), 0, (5, 3))
        )
        player.observe(
            picture({(3, 1), (4, 1), (5, 1)}, food | {(2, 4)}), no_calibration, 0.4
        )
        self.assertIsNone(player.head)
        self.assertIsNone(player.food)
        self.assertEqual(
            player.decide(
                SimpleNamespace(frames=[], elapsed_s=0.4, image=b""), no_calibration
            ),
            SKIP,
        )


if __name__ == "__main__":
    unittest.main()
