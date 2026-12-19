"""Verify the bounded post-game summary with ties, multi-turn gaps and legacy events."""

from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from practice_timing import reconcile_calls


def example(frame, width, clocks=True):
    start = frame * 100_000_000
    turn = dict(
        frame=frame,
        seconds=frame / 20,
        grid_frames=4,
        fps=20,
        tool="skip",
        previous={},
        relay_ms=width / 1_000_000,
    )
    event = dict(
        frame=frame,
        seconds=frame / 20,
        ok=True,
        agent_wall_ns=1000,
        agent_thread_cpu_ns=600,
    )
    if clocks:
        turn["gateway_clock"] = dict(
            session="test",
            request_start_ns=start,
            request_ready_ns=start + 1000,
            reply_ns=start + width,
            preparation_cpu_ns=800,
        )
        event["agent_clock"] = dict(
            session="test", start_ns=start + 1500, end_ns=start + 2500
        )
    return turn, event


def reconcile(pairs, clocks=True):
    turns, events = zip(*pairs)
    with TemporaryDirectory() as temp:
        path = Path(temp)
        (path / "turns.jsonl").write_text("".join(json.dumps(t) + "\n" for t in turns))
        return reconcile_calls(
            StringIO("".join(json.dumps(e) + "\n" for e in events)),
            path,
            expected_session="test" if clocks else None,
        )


class TestReportedGaps(unittest.TestCase):
    def test_slowest_eight_gaps_ties_and_multiple_missing_turns(self):
        # Each exchange except the last precedes two missing decisions.
        result = reconcile(
            [example(4 + i * 12, (7 + min(i, 8)) * 1_000_000) for i in range(11)]
        )
        self.assertEqual(
            (result["bounded_missing_frames"], result["gap_replies"]), (20, 10)
        )
        examples = result["longest_gap_replies"]
        self.assertEqual(
            [r["frame"] for r in examples], [100, 112, 88, 76, 64, 52, 40, 28]
        )
        self.assertEqual(
            [
                (r["next_frame"], r["first_missing"], r["last_missing"], r["missed"])
                for r in examples
            ],
            [(r["frame"] + 12, r["frame"] + 4, r["frame"] + 8, 2) for r in examples],
        )
        self.assertTrue(all(r["agent_thread_cpu_ns"] == 600 for r in examples))

    def test_no_gap_and_no_synthetic_end_gap(self):
        report = reconcile([example(8, 3000), example(12, 3000)])
        self.assertEqual(
            (report["gap_replies"], report["longest_gap_replies"]), (0, [])
        )

    def test_legacy_turns_keep_legacy_receipt(self):
        report = reconcile(
            [example(4, 3000, False), example(12, 3000, False)], clocks=False
        )
        self.assertEqual(report, {"file": "decision-timings.jsonl", "paired_calls": 2})
