"""Exercise the delivery failures the practice score alone cannot distinguish."""

import copy
import gzip
import json
import sys
import unittest
from pathlib import Path
from runpy import run_path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit import checked_rows, read


class DeliveryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = HERE / "records/parent"
        cls.pin = read(HERE / "freeze.json")["notebooks"]["parent"]
        checker = HERE.parent / "round-entry/stock-flight/score.py"
        cls.accepted = staticmethod(run_path(str(checker))["accepted"])
        cls.native = read(cls.folder / "gga_run_details.json")
        cls.rows = cls.verify()[1]

    @classmethod
    def verify(cls):
        return checked_rows(cls.folder, 600, cls.pin, cls.accepted, archived=True)

    def test_excluded_replays(self):
        trial = read(HERE / "freeze.json")["notebooks"]["trial"]
        for name in ("initial", "retry"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "incomplete decision record"):
                checked_rows(HERE / "records" / name, 600, trial, self.accepted, archived=True)

    def test_native_failures_with_clean_turns(self):
        for path, value in (
            (("status",), "aborted"),
            (("render_stats", "input_timeouts"), 1),
            (("cadence_stats", "dropped"), 1),
            (("cadence_stats", "reloads"), 1),
        ):
            native = copy.deepcopy(self.native)
            target = native["per_game_results"][0]
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value

            def altered(file, record=native):
                return record if file.name == "gga_run_details.json" else read(file)

            with self.subTest(field=path), patch("audit.read", altered), self.assertRaises(AssertionError):
                self.verify()

    def test_ledger_failures_with_clean_summary(self):
        for error in ("frame", "missing", "ok", "tool", "run_frame"):
            changed = copy.deepcopy(self.rows[1])
            if error == "frame":
                changed["frame"] += 1
            elif error != "missing":
                changed["previous"][error] = {"ok": False, "tool": "wait", "run_frame": 0}[error]
            rows = self.rows[:1] + ([] if error == "missing" else [changed]) + self.rows[2:]
            content = b"\n".join(json.dumps(r).encode() for r in rows)
            with (
                self.subTest(error=error),
                patch.object(gzip, "decompress", return_value=content),
                self.assertRaises(AssertionError),
            ):
                self.verify()


if __name__ == "__main__":
    unittest.main()
