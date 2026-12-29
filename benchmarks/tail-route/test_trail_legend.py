import unittest
from itertools import permutations
from types import SimpleNamespace

from agent import UnfamiliarGame
from growing_trail import trail_keys


GOAL = "Collect food to grow the moving chain. Avoid hitting your body. Crossing an edge wraps you."

def configured(controls):
    player = UnfamiliarGame()
    player.configure(controls.lower(), GOAL.lower())
    return player.trail


class DocumentedTrailTurns(unittest.TestCase):
    def test_keys_follow_the_directions_in_the_brief(self):
        for keys in permutations("fjku"):
            words = zip(("right", "down", "left", "up"), keys)
            brief = "Steer the chain using " + ", ".join(f"{k} ({d})" for d, k in words) + "."
            trail = configured(brief)
            self.assertEqual(trail.keys, keys)
            self.assertTrue(trail.wrap)

    def test_turn_sentences_apply_to_the_snake(self):
        trail = configured("To turn the moving chain, press F to go left, press K to go down, press J to go up and press U to go right.")
        self.assertEqual(trail.keys, ("u", "k", "f", "j"))

    def test_an_incomplete_assignment_takes_precedence_over_an_arrow_hint(self):
        trail = configured("Steer the chain using L (right), J (left) and K (up). Arrow keys pan the camera.")
        self.assertEqual(trail.keys, ())
        self.assertEqual(trail.decide(SimpleNamespace(), None), ("skip", {}))

    def test_a_complete_camera_mapping_has_no_trail_binding(self):
        self.assertEqual(configured("Turn the camera using L (right), H (left), J (down), K (up).").keys, ())

    def test_rejected_trail_keys_do_not_fall_through_to_generic_motion(self):
        for brief in ("Move the camera with the arrow keys. Turn the moving chain.",
                      "Never steer with WASD.", "Use WASD to move the menu cursor. The chain keeps moving."):
            trail = configured(brief)
            self.assertEqual(trail.keys, ())
            self.assertEqual(trail.decide(SimpleNamespace(), None), ("skip", {}))

    def test_conventional_and_nontrail_rules(self):
        self.assertEqual(configured("Turn with WASD.").keys, ("d", "s", "a", "w"))
        self.assertEqual(configured("Use the arrow keys to turn.").keys, ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp"))
        self.assertIsNone(trail_keys("Turn with WASD.", "Slide two tiles together."))
