import unittest
from agent import direction_keys, sliding_keys


class SpokenDirectionsTest(unittest.TestCase):
    def test_verb_binds_each_key_without_reordering(self):
        self.assertEqual(direction_keys("to walk, press b to go down, tap n to step right, "
                                        "use x to move up, hit u to walk left."), ("n","b","u","x"))

    def test_quoted_and_subject_keys(self):
        self.assertEqual(direction_keys("walk: tap the 'b' key to step down, n takes you right, "
                                        "x takes you up and u takes you left."), ("n","b","u","x"))

    def test_numbered_tiles_use_the_same_instructions(self):
        brief = "to slide tiles, press b to go down, n takes you right, x takes you up, u takes you left."
        self.assertEqual(sliding_keys(brief, "tiles with the same number merge."), ("n","b","u","x"))

    def test_whole_scope_and_each_clause_must_allow_motion(self):
        for prefix, bad in (("walk", "do not press b to go down"), ("walk", "b takes you left or down"),
                            ("move the camera", "b takes you down"), ("walk", "tap the b key to pan down"),
                            ("walk", "tap the 'b\" key to step down")):
            text = prefix + ", " + bad + ", n takes you right, x takes you up, u takes you left."
            self.assertFalse(direction_keys(text))
