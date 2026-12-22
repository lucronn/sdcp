import unittest

from agent import supports_cave_controls


class PicturedMiningTests(unittest.TestCase):
    goal = "Collect stone and keep the base alive."
    dig = "Left-click a rock to dig. "
    build = "Hover a construction site and press Q, W, E or R to build."

    def accepts(self, controls, goal=None):
        return supports_cave_controls(controls.lower(), (goal or self.goal).lower())

    def test_compatible_orders(self):
        self.assertTrue(self.accepts(self.dig + self.build))
        self.assertTrue(self.accepts(self.build + " Mine a block with the primary mouse button."))

    def test_different_mouse_binding(self):
        self.assertFalse(self.accepts("Left-click a rock to examine it, right-click to mine. " + self.build))

    def test_different_build_binding(self):
        self.assertFalse(self.accepts(self.dig + self.build.replace("Q, W, E or R", "1, 2, 3 or 4")))
        self.assertFalse(self.accepts(self.dig + self.build.replace("to build", "to scroll")))

    def test_different_objective(self):
        self.assertFalse(self.accepts(self.dig + self.build, "Collect stone and sort it by shape."))
        self.assertFalse(self.accepts(self.dig + self.build, self.goal + " Do not excavate the tunnels."))
