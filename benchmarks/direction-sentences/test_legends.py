"""Exercise adjacent, interrupted and conflicting movement instructions."""
from pathlib import Path
import sys
import unittest


class LegendTests(unittest.TestCase):
    def test_boundaries(self):
        for sep in (". ", "\n", "\r\n", "; "):
            fields = ["press B to go down", "n takes you right", "tap Q to walk up", "use U to move left"]
            with self.subTest(separator=sep):
                for scope, options in (("Walk", {}), ("Steer", {"steering": True}), ("Slide", {"tiles": True})):
                    brief = scope + ":\n" + sep.join(fields) + ". Escape pauses."
                    self.assertEqual(listed_direction_keys(brief, **options), ("n", "b", "u", "q"))

    def test_distinct_controls(self):
        self.assertEqual(listed_direction_keys("Walk: x=right. m=down; up=t\nleft=z."), ("x", "m", "z", "t"))

    def test_wrapped_lists(self):
        for scope in ("Walk: ", "Walk with\n", "Walk by pressing\n", "Walk,\n"):
            for sep in (";\n", ",\r\n", ", and\n", "\n", ".\n"):
                with self.subTest(scope=scope, sep=sep):
                    brief = scope + sep.join(("w=up", "a=left", "s=down", "d=right")) + "."
                    self.assertEqual(listed_direction_keys(brief), ("d", "s", "a", "w"))

    def test_ambiguous(self):
        for interruption in ("Walk: ", "Move the camera: ", "Never ", "Use WASD instead. ", "Pause. "):
            with self.subTest(interruption=interruption):
                brief = "Walk: w=up. a=left. " + interruption + "s=down. d=right."
                self.assertEqual(listed_direction_keys(brief), ())
        for tail in ("y=left.", "a=left.", "Walk: up=q, down=b, left=a, right=d.",
                     "Never press A to move left.", "Or press Q to move left.", "And press Q to move left."):
            with self.subTest(tail=tail):
                brief = "Walk: w=up. a=left. s=down. d=right. " + tail
                self.assertEqual(listed_direction_keys(brief), ())

    def test_unrelated(self):
        for scope in ("Menu", "Move the camera", "Use the mouse to pan", "Do not walk"):
            brief = scope + ": w=up. a=left. s=down. d=right."
            self.assertIsNone(listed_direction_keys(brief))


if __name__ == "__main__":
    modules, kit = (Path(arg).resolve() for arg in sys.argv[1:])
    sys.path[:0] = [str(modules), str(kit)]
    from agent import listed_direction_keys

    if Path(sys.modules["agent"].__file__).resolve() != modules / "agent.py":
        raise RuntimeError("Expected the emitted agent")
    unittest.main(argv=sys.argv[:1])
