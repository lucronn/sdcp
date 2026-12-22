"""Check the scouting decision at a strict win, tie, possible better choice and low energy."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

import agent


class ScoutingOrder(unittest.TestCase):
    def test_unknown_robot_and_identified_generator(self):
        known = (364, 252)
        for unknown, energy, expected, target in (
            ((460, 252), 20, "click", known),
            ((428, 252), 20, "move", (428, 252)),
            ((396, 252), 20, "move", (396, 252)),
            ((460, 252), 0, "move", (460, 252)),
        ):
            with self.subTest(unknown=unknown, energy=energy):
                manager = agent.CaveManager()
                manager.active = True
                manager.core = (396, 252)
                manager.robots[known] = "generator"
                obs = SimpleNamespace(elapsed_s=1.0, frame=20, image=b"", held={},
                                      info={"width": 960, "height": 540, "grid_frames": 4})
                with (patch.object(agent, "cave_image"),
                      patch.object(manager, "read_balances", return_value=(energy, 0, 0)),
                      patch.object(agent, "cave_tiles", return_value={known: "robot", unknown: "robot"})):
                    self.assertEqual(manager.decide(obs), (expected, {"x": target[0], "y": target[1]}))
                    self.assertEqual(manager.order.point, target)


if __name__ == "__main__":
    unittest.main()
