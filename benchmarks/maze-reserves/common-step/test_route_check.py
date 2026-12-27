"""Keep the original unique-arrow rule and verify opt-in shared routes."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from route_check import check_route

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "maze-flower-approach/shared-arrow"))
from replay import check_paths


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.cells = list("#" * 600)
        self.cells[124:132] = "@..f...>"
        self.pair = SimpleNamespace(middle=125, flower=127, second_key="ArrowRight")

    def test_straight_road_is_valid_for_both(self):
        classic = check_paths(self.cells, self.pair)
        self.assertEqual(classic, check_paths(self.cells, self.pair, allow_tied_paths=True))
        self.assertEqual(check_route("".join(self.cells), 124, 125, 126, 127)["tied_cases"], 0)

    def test_fork_needs_explicit_tie_support(self):
        self.cells[155:158] = "..."
        with self.assertRaises(AssertionError):
            check_paths(self.cells, self.pair)
        evidence = check_paths(self.cells, self.pair, allow_tied_paths=True)
        ties = [p for p in evidence if len(p["arrows"]) > 1]
        self.assertEqual([p["destination"] for p in ties], [157])
        proof = check_route("".join(self.cells), 124, 125, 126, 127)
        self.assertEqual(proof, dict(distance=2, cases=4, tied_cases=1, common=[126]))

    def test_wrong_arrow_remains_invalid_even_at_a_fork(self):
        self.cells[155:158] = "..."
        self.pair.second_key = "ArrowDown"
        with self.assertRaises(AssertionError):
            check_paths(self.cells, self.pair, allow_tied_paths=True)
        with self.assertRaises(ValueError):
            check_route("".join(self.cells), 124, 125, 155, 127)


if __name__ == "__main__":
    unittest.main()
