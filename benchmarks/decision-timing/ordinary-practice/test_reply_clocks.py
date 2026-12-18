"""Ordinary same-host profiling must account for each received reply and bounded gap."""

import io
import json
import tempfile
import unittest
from pathlib import Path

from practice_timing import local_session, new_clock, reconcile_calls


class ReplyClockTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.session = local_session(new_clock())

    def pair(self, frame):
        start = frame * 10000
        gateway = {
            "session": self.session,
            "request_start_ns": start,
            "request_ready_ns": start + 1500,
            "reply_ns": start + 6500,
            "preparation_cpu_ns": 1200,
        }
        agent = {
            "session": self.session,
            "start_ns": start + 2300,
            "end_ns": start + 4600,
        }
        turn = {
            "frame": frame,
            "seconds": frame / 20,
            "relay_ms": 0.006,
            "grid_frames": 4,
            "fps": 20,
            "tool": "skip",
            "gateway_clock": gateway,
        }
        event = {
            "frame": frame,
            "seconds": frame / 20,
            "agent_clock": agent,
            "agent_wall_ns": 2300,
            "agent_thread_cpu_ns": 1700,
            "ok": True,
        }
        return turn, event

    def run_pairs(self, pairs):
        turns, events = zip(*pairs)
        as_lines = lambda x: "".join(json.dumps(row) + "\n" for row in x)
        (self.folder / "turns.jsonl").write_text(as_lines(turns))
        result = reconcile_calls(
            io.StringIO(as_lines(events)), self.folder, expected_session=self.session
        )
        return result, [
            json.loads(x)
            for x in (self.folder / result["file"]).read_text().splitlines()
        ]

    def test_receipt_and_gaps_are_kept_on_the_preceding_observed_turn(self):
        a, b, c = [self.pair(f) for f in (4, 16, 20)]
        b[0]["previous"] = {
            "frame": 16,
            "tool": "skip",
            "ok": True,
            "run_frame": 5,
            "received_frame": 12,
            "wall_latency_s": 0.35,
        }
        stats, rows = self.run_pairs((a, b, c))
        self.assertEqual(stats["bounded_missing_frames"], 2)
        four, sixteen, last = rows
        self.assertEqual(
            four["intervals"],
            {
                "prepare_ns": 1500,
                "ready_to_agent_ns": 800,
                "agent_ns": 2300,
                "agent_to_return_ns": 1900,
                "elapsed_ns": 6500,
                "preparation_cpu_ns": 1200,
            },
        )
        self.assertEqual(four["following_gap"]["receipt"], b[0]["previous"])
        self.assertEqual(four["following_gap"]["accounting"]["wall_clock_only"], 2)
        self.assertEqual(
            (four["following_gap"]["first"], four["following_gap"]["last"]), (8, 12)
        )
        self.assertNotIn("following_gap", sixteen)
        self.assertNotIn("following_gap", last)
        self.assertNotIn("following_gap", self.run_pairs([self.pair(4)])[1][0])

    def test_unknown_cadence_has_no_attribution(self):
        a, b = self.pair(4), self.pair(12)
        del a[0]["grid_frames"]
        self.assertNotIn("following_gap", self.run_pairs([a, b])[1][0])

    def test_bad_pair_preserves_previous_result(self):
        self.run_pairs([self.pair(4)])
        target = self.folder / "decision-timings.jsonl"
        prior = target.read_bytes()
        for changes in (
            "missing-agent",
            "missing-gateway",
            "missing-both",
            "different-run",
            "inverted",
            "agent-duration",
            "bad-total",
            "clock-overlap",
            "negative-cpu",
            "noninteger",
        ):
            with self.subTest(changes):
                a, b = self.pair(4), self.pair(8)
                g, n = b[0]["gateway_clock"], b[1]["agent_clock"]
                if changes in ("missing-agent", "missing-both"):
                    del b[1]["agent_clock"]
                if changes in ("missing-gateway", "missing-both"):
                    del b[0]["gateway_clock"]
                if changes == "different-run":
                    n["session"] = new_clock()["session"]
                if changes == "inverted":
                    n["start_ns"] = g["request_start_ns"] - 1
                if changes == "agent-duration":
                    b[1]["agent_wall_ns"] += 1
                if changes == "bad-total":
                    g["reply_ns"] += 10
                if changes == "negative-cpu":
                    g["preparation_cpu_ns"] = -1
                if changes == "noninteger":
                    g["request_ready_ns"] = True
                if changes == "clock-overlap":
                    for marks, keys in (
                        (g, ("request_start_ns", "request_ready_ns", "reply_ns")),
                        (n, ("start_ns", "end_ns")),
                    ):
                        for key in keys:
                            marks[key] -= 40000
                with self.assertRaises(ValueError):
                    self.run_pairs([a, b])
                self.assertEqual(target.read_bytes(), prior)
                self.assertEqual(list(self.folder.glob(".decision-timings-*")), [])

    def test_clock_domain(self):
        d = new_clock()
        self.assertEqual(local_session(d), d["session"])
        for alternate in (dict(d, implementation="foreign"), dict(d, session="broken")):
            with self.assertRaises(ValueError):
                local_session(alternate)
