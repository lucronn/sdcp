import unittest
from types import SimpleNamespace
from paddle import RallyPlayer, rally_bindings


class RallyTest(unittest.TestCase):
    goal = "Use both paddles to keep the ball in play."
    words = "Use W and S to move the left paddle up and down. Use the up and down arrow keys to move the right paddle."

    def test_separate_sides(self):
        self.assertEqual(rally_bindings(self.words, self.goal), {"left": ("w", "s"), "right": ("ArrowUp", "ArrowDown")})
        swapped = self.words.replace("left", "swap").replace("right", "left").replace("swap", "right")
        self.assertEqual(rally_bindings(swapped, self.goal)["right"], ("w", "s"))

    def test_unclear_controls(self):
        self.assertIsNone(rally_bindings(self.words, "Return the ball with your paddle."))
        for bad in [self.words.split(".")[0], self.words.replace("left paddle", "right paddle"),
                    self.words.replace("W and S", "W and W"), self.words.replace("Use W", "Never use W")]:
            self.assertEqual(rally_bindings(bad, self.goal), {})

    def test_missing_evidence(self):
        player = RallyPlayer({"left": ("w", "s"), "right": ("ArrowUp", "ArrowDown")})
        for held, tool in [({}, "skip"), ({"keys": ["w"]}, "wait")]:
            obs = SimpleNamespace(held=held, frames=[], elapsed_s=.2)
            self.assertEqual(player.decide(obs, None, None)[0], tool)
