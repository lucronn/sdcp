import unittest
from unittest.mock import patch

from practice_timing import following_gap, reply_intervals
from report import gap_replies


class GapReplies(unittest.TestCase):
    def setUp(self):
        self.profile = dict(session="test")
        self.before = dict(frame=4, seconds=.2, grid_frames=4, fps=20, tool="press_key", relay_ms=428)
        self.after = dict(
            frame=16, seconds=.8, grid_frames=4, fps=20, relay_ms=8,
            previous=dict(frame=16, tool="press_key", ok=True, run_frame=13,
                          received_frame=13, wall_latency_s=.428),
        )
        self.gateway = dict(
            session="test", request_start_ns=0, request_ready_ns=2_000_000,
            preparation_cpu_ns=1_000_000, reply_ns=428_000_000,
        )
        self.event = dict(
            frame=4, seconds=.2, ok=True, agent_wall_ns=423_000_000, agent_thread_cpu_ns=11_000_000,
            agent_clock=dict(session="test", start_ns=4_000_000, end_ns=427_000_000),
        )
        self.detail = self.after["preceding_gap_clock"] = dict(
            issued_frame=4, next_frame=16, missed=2, gateway_clock=self.gateway, participant=self.event,
            accounting=following_gap(self.before, self.after)["accounting"],
            intervals=reply_intervals(dict(self.before, gateway_clock=self.gateway), self.event, "test"),
        )
        self.turns = [self.before, self.after]
        self.gap = dict(issued_frame=4, next_frame=16, missing_frames=[8, 12])

    def test_earlier_command_uses_next_receipt_and_its_own_round_trip(self):
        self.assertEqual(gap_replies(self.turns, self.profile), [dict(
            self.gap, run_frame=13, received_frame=13, prepare_ms=2, to_callback_ms=2,
            callback_ms=423, thread_cpu_ms=11, callback_less_thread_cpu_ms=412,
            return_ms=1, elapsed_ms=428,
        )])

    def test_incomplete_or_inconsistent_clock_keeps_only_missing_frames(self):
        for record, field, value in (
            (self.profile, "session", "different"),
            (self.gateway, "session", "different"),
            (self.event["agent_clock"], "session", "different"),
            (self.detail, "gateway_clock", None),
            (self.event, "agent_clock", None),
            (self.event, "frame", 16),
            (self.event, "seconds", .8),
            (self.event, "ok", False),
            (self.event, "agent_thread_cpu_ns", 424_000_000),
            (self.event, "agent_wall_ns", 423_000_001),
            (self.gateway, "request_ready_ns", 5_000_000),
            (self.gateway, "request_start_ns", False),
            (self.detail["intervals"], "agent_ns", 1),
            (self.before, "relay_ms", 428.001),
            (self.after["previous"], "received_frame", 14),
            (self.after["previous"], "tool", "skip"),
            (self.after["previous"], "frame", 12),
            (self.detail, "next_frame", 20),
        ):
            with self.subTest(field=field, value=value), patch.dict(record, {field: value}):
                self.assertEqual(gap_replies(self.turns, self.profile),
                                 [dict(self.gap, timing_unavailable=True)])

    def test_legacy_and_adjacent_records(self):
        self.assertEqual(gap_replies(self.turns, None), [dict(self.gap, timing_unavailable=True)])
        del self.after["preceding_gap_clock"]
        self.assertEqual(gap_replies(self.turns, self.profile), [dict(self.gap, timing_unavailable=True)])
        self.after.update(frame=8, seconds=.4)
        self.assertEqual(gap_replies(self.turns, None), [])

    def test_matching_accounting_still_requires_a_confirmed_command_and_outer_clock(self):
        for changes in (dict(tool="skip"), dict(ok=False), dict(wall_latency_s=.427)):
            with self.subTest(changes=changes), patch.dict(self.after["previous"], changes):
                self.detail["accounting"] = following_gap(self.before, self.after)["accounting"]
                self.assertEqual(gap_replies(self.turns, self.profile),
                                 [dict(self.gap, timing_unavailable=True)])
