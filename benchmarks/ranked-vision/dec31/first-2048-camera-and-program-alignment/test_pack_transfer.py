from errno import ENOSPC
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from compare_pack_transfer import common_input_frames
from compare_hosts import active_input_alignment, delivery_clocks
from judge_schedule import read
from prepare_pack_transfer import seal


class SealTests(unittest.TestCase):
    def test_failed_write_leaves_no_partial_receipt(self):
        def interrupt_write(path, _record):
            path.write_text('{"numbered": ')
            raise OSError(ENOSPC, "No space left on device")

        with TemporaryDirectory() as scratch:
            path = Path(scratch) / "comparison.json"
            record = {"numbered": "owner/practice/1"}
            with patch("prepare_pack_transfer.save", side_effect=interrupt_write):
                with self.assertRaises(OSError) as failed:
                    seal(path, record)
            self.assertEqual(failed.exception.errno, ENOSPC)
            self.assertEqual(list(Path(scratch).iterdir()), [])
            seal(path, record)
            seal(path, record)
            with self.assertRaises(ValueError):
                seal(path, {"numbered": "owner/practice/2"})
            self.assertEqual(read(path), record)


class PackInputComparisonTests(unittest.TestCase):
    def test_adjacent_matches_preserve_order_use_each_program_once_and_keep_exact_anchors(self):
        def trace(actions, missing_clock=None, width=4):
            turns = [{"frame": 0, "grid_frames": width}]
            accepted = {}
            for i, key in enumerate(actions, start=1):
                grid = i * width
                accepted[grid] = ("skip", {}) if key is None else ("press_key", {"key": key})
                receipt = {"frame": grid, "run_frame": grid - 2, "received_frame": grid - 1}
                if grid == missing_clock:
                    receipt["received_frame"] = grid
                turns.append({"frame": grid, "grid_frames": width, "previous": receipt})
            return None, turns, accepted

        local = trace(["A", "B", "A", "X", None, "Y", None, "Z", "Q", "E"])
        reference = trace(["B", "A", None, "X", "Y", None, None, None, "T", "E"], missing_clock=40)
        result = active_input_alignment(local, reference)
        self.assertEqual([(p["local_frame"], p["reference_frame"]) for p in result["shifted_programs"]],
                         [(8, 4), (12, 8), (24, 20)])
        self.assertEqual(result["counts"], dict(local_active=8, reference_active=5,
                         local_unusable_clock=0, reference_unusable_clock=1, exact_grid=1,
                         local_one_grid_early=0, local_one_grid_late=3,
                         unmatched_local=4, unmatched_reference=1))
        crossed = active_input_alignment(trace(["A", "B"]), trace(["B", "A"]))
        self.assertEqual(len(crossed["shifted_programs"]), 1)
        repeated = active_input_alignment(trace(["A", "A", None]), trace([None, "A", "A"]))
        self.assertEqual(repeated["counts"]["exact_grid"], 1)
        self.assertEqual(repeated["shifted_programs"], [])
        early = active_input_alignment(trace(["A", None, "B"]), trace([None, "A", None]))
        self.assertEqual(early["counts"]["local_one_grid_early"], 1)
        with self.assertRaises(ValueError):
            active_input_alignment(local, trace(["A"], width=2))

    def test_compares_both_hosts_on_the_same_valid_clocks(self):
        skip = ("skip", {})
        key = ("press_key", {"key": "ArrowUp"})

        def trace(programs, arrivals):
            turns = [{"frame": 0}]
            for grid in sorted(programs):
                run, counted = arrivals[grid]
                turns.append({"frame": grid, "previous": {"received_frame": counted, "run_frame": run, "frame": grid}})
            return None, turns, programs

        kaggle = trace({4: key, 8: skip, 12: key}, {4: (3, 3), 8: (7, 7), 12: (11, 11)})
        mac = trace({4: key, 8: key, 12: key}, {4: (1, 2), 8: (7, 7), 12: (11, 11)})
        linux = trace({4: key, 8: skip, 12: key}, {4: (3, 3), 8: (7, 7), 12: (13, 11)})
        self.assertEqual(delivery_clocks(mac)[4].run_frame, 1)
        self.assertEqual(delivery_clocks(mac)[4].received_frame, 2)
        self.assertEqual(delivery_clocks(mac)[4].effect_frame, 4)
        compared = common_input_frames(mac, linux, kaggle)
        self.assertEqual(compared["shared_timed_acknowledgements"], 2)
        self.assertEqual(compared["kaggle_non_skip"], 1)
        self.assertEqual(compared["mac"], {"same_program": 1, "same_program_and_effective_frame": 1,
                                          "same_non_skip_program_and_effective_frame": 1,
                                          "same_program_and_counted_arrival_frame": 0,
                                          "same_program_and_rendered_arrival_frame": 0,
                                          "acted_during_kaggle_skip": 1})
        self.assertEqual(compared["linux"]["same_program_and_effective_frame"], 2)
        self.assertEqual(compared["linux"]["same_non_skip_program_and_effective_frame"], 1)
        self.assertEqual(compared["timed_on_each_host"], {"mac": 3, "linux": 2, "kaggle": 3})
