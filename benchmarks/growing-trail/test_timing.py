from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from build import HERE, early_module


class TurnTimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        path = early_module(Path(tmp.name))
        assert (
            sha256(path.read_bytes()).hexdigest()
            == json.loads((HERE / "early-identity.json").read_bytes())["module"]
        )
        spec = importlib.util.spec_from_file_location("trail_timing_under_test", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        cls.addClassCleanup(sys.modules.pop, spec.name)
        spec.loader.exec_module(module)
        cls.timing = module.TurnTiming

    @staticmethod
    def receipt(frame):
        return dict(
            tool="press_key",
            ok=True,
            frame=frame + 4,
            run_frame=frame + 1,
            received_frame=frame + 1,
        )

    def test_two_measured_turns_are_needed_before_looking_ahead(self):
        t = self.timing()
        for frame in (40, 84):
            t.issue(frame, 0, 1, True)
            self.assertEqual(t.receive(frame + 4, self.receipt(frame)), 1)
            t.motion(0)
            self.assertFalse(t.leads_one_cell())
            t.receive(frame + 8, {"tool": "skip", "ok": True})
            t.motion(1)
            self.assertEqual(t.leads_one_cell(), frame == 84)
        t.issue(100, 1, 2, True)
        t.receive(104, self.receipt(100))
        t.motion(2)
        self.assertFalse(t.leads_one_cell())

    def test_receipts_from_a_different_turn_or_an_interrupted_press_are_discarded(self):
        for change in (
            {"frame": 48},
            {"run_frame": 39},
            {"tool": "skip"},
            {"ok": False},
            {"replaced": True},
            {"dropped": True},
        ):
            t = self.timing()
            t.issue(40, 0, 1, True)
            self.assertIsNone(t.receive(44, self.receipt(40) | change))
            t.motion(0)
            t.motion(1)
            self.assertEqual(list(t.samples), [])
            self.assertFalse(t.leads_one_cell())


if __name__ == "__main__":
    unittest.main()
