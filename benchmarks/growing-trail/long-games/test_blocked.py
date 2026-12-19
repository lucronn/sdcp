from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent
# Run against the module restored from the two public patches, or the staged source.
from tempfile import TemporaryDirectory
import importlib.util
import subprocess

sys.path.insert(0, str(ROOT.parent))
from build import early_module


class BlockedTurnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        source = early_module(tmp.name)
        subprocess.run(
            ["patch", "-p1", "-i", str(ROOT / "steer-when-blocked.patch")],
            cwd=tmp.name,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        spec = importlib.util.spec_from_file_location("blocked_turn_source", source)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        cls.addClassCleanup(sys.modules.pop, spec.name)
        spec.loader.exec_module(module)
        cls.module = module

    def test_open_straight_ahead_does_not_prompt_a_turn(self):
        self.assertIsNone(self.module.escape_turn((1, 1), 0, {(1, 1)}, (7, 5), False))

    def test_blocked_forward_and_reverse_allow_only_open_sides(self):
        start = (3, 2)
        walls = {start, (2, 2), (4, 2), (3, 1)}
        self.assertEqual(self.module.escape_turn(start, 0, walls, (6, 5), False), 1)
        self.assertIsNone(
            self.module.escape_turn(start, 0, walls | {(3, 3)}, (6, 5), False)
        )

    def test_a_genuine_dead_end_loses_to_an_open_side(self):
        start = (3, 3)
        walls = {start, (3, 2), (4, 2), (5, 3), (4, 4)}
        self.assertEqual(self.module.escape_turn(start, 3, walls, (7, 7), False), 2)

    def test_missing_or_mixed_turn_receipts_do_not_establish_a_horizon(self):
        timing = self.module.TurnTiming()
        timing.moves = 1
        self.assertIsNone(timing.measured_steps())
        timing.samples.extend([0, 1])
        self.assertIsNone(timing.measured_steps())
        timing.samples.append(1)
        self.assertEqual(timing.measured_steps(), 1)
        timing.moves = 2
        self.assertIsNone(timing.measured_steps())


if __name__ == "__main__":
    unittest.main()
