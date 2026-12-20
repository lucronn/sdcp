"""The last partial host sample must stay distinct from an observed game end."""

from copy import deepcopy
import unittest

from check import FIELDS, measure_trace


class DiskTraceTest(unittest.TestCase):
    def setUp(self):
        self.devices = {
            "software": {"file": "runtime.sqfs"},
            "virtio0": {"file": "boot.qcow2"},
        }
        self.rows = []
        for i, (seconds, started, restarts, finished) in enumerate(
            [
                (0, False, 0, False),
                (2, True, 0, False),
                (20, True, 0, False),
                (65, True, 1, False),
                (69, True, 1, True),
                (70, True, 1, True),
            ]
        ):
            counters = {name: dict.fromkeys(FIELDS, 0) for name in self.devices}
            counters["software"].update(
                rd_bytes=10_000 * i,
                rd_operations=10 * i,
                rd_total_time_ns=800_000_000 * i,
            )
            counters["virtio0"].update(wr_bytes=4096 * i, wr_operations=i)
            self.rows.append(
                dict(
                    host_ns=seconds * 10**9,
                    game_started=started,
                    evaluation_complete=finished,
                    relaunches=restarts,
                    devices=counters,
                    host_process_read_bytes=1024 * i,
                )
            )

    def test_only_measured_boundaries_and_disks(self):
        report = measure_trace(self.rows, self.devices)
        self.assertTrue(report["game_end_seen"])
        self.assertEqual(report["game"]["sampled_s"], 67)
        self.assertEqual(report["game"]["disks"]["runtime.sqfs"]["read_bytes"], 30_000)
        self.assertEqual(report["game"]["disks"]["boot.qcow2"]["write_bytes"], 12_288)
        self.assertEqual(report["game"]["qemu_process_storage_read_bytes"], 3072)
        (window,) = report["relaunch_windows"]
        self.assertEqual(window["sampled_s"], 45)
        self.assertEqual(window["disks"]["runtime.sqfs"]["read_request_s"], 0.8)

    def test_unobserved_end_stays_partial(self):
        report = measure_trace(self.rows[:4], self.devices)
        self.assertFalse(report["game_end_seen"])

    def test_reset_or_late_attach_is_detected(self):
        rows = deepcopy(self.rows)
        rows[3]["devices"]["software"]["rd_bytes"] = 0
        with self.assertRaises(AssertionError):
            measure_trace(rows, self.devices)
        with self.assertRaisesRegex(ValueError, "beginning"):
            measure_trace(self.rows[1:], self.devices)


if __name__ == "__main__":
    unittest.main()
