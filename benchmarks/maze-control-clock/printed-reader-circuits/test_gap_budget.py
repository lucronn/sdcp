import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from practice_gap_clocks import missed_decision_budget
from practice_notebook import game_receipt
from practice_timing import following_gap, reply_intervals


def gap():
    # The organizer handed out frame 5. Opportunities at 8 and 12 were due 150 and 350 ms later.
    before = dict(frame=4, seconds=.2, fps=20, grid_frames=4, tool="skip", relay_ms=450.0)
    after = dict(frame=16, seconds=.8, fps=20, grid_frames=4,
                 previous=dict(frame=16, ok=True, tool="skip", run_frame=5, received_frame=14, wall_latency_s=.45))
    gateway = dict(session="same", request_start_ns=100_000_000, request_ready_ns=120_000_000,
                   reply_ns=550_000_000, preparation_cpu_ns=1_000_000)
    event = dict(frame=4, seconds=.2, ok=True, agent_wall_ns=200_000_000, agent_thread_cpu_ns=50_000_000,
                 agent_clock=dict(session="same", start_ns=220_000_000, end_ns=420_000_000))
    after["preceding_gap_clock"] = dict(issued_frame=4, next_frame=16, missed=2,
        accounting=following_gap(before, after)["accounting"], participant=event, gateway_clock=gateway,
        intervals=reply_intervals(dict(before,gateway_clock=gateway),event,"same"))
    return before, after


class TestBudget(unittest.TestCase):
    def test_two_deadlines_from_one_real_time_interval(self):
        before, after = gap()
        with TemporaryDirectory() as work:
            folder = Path(work)
            (folder/"turns.jsonl").write_text("\n".join(map(json.dumps,(before, after)))+"\n")
            witness = SimpleNamespace(folder=folder, peak=None, count=2, gap_clocks_enabled=True)
            receipt = game_receipt("sample", .5, dict(action_errors=0, dropped=0), {}, witness, "book", "source")
        report = receipt["missed_decision_budget"]
        self.assertEqual((report["missed"], report["measured_deadlines"]), (2,2))
        self.assertEqual(report["outside_callback_exhausts_budget"], 1)
        self.assertEqual(report["without_thread_cpu_exhausts_budget"], 2)
        row, = report["replies"]
        self.assertEqual([(d["frame"], d["latest_ms"]) for d in row["deadlines"]], [(8,150), (12,350)])
        self.assertEqual((row["outside_callback_ns"], row["elapsed_less_thread_cpu_ns"]), (250_000_000,400_000_000))

    def test_legacy_stale_and_inconsistent_clocks_remain_unattributed(self):
        for fault in ("absent", "session", "cpu", "frame"):
            with self.subTest(fault=fault):
                before, after = gap()
                detail = after["preceding_gap_clock"]
                if fault == "absent":
                    del after["preceding_gap_clock"]
                elif fault == "session":
                    detail["gateway_clock"]["session"]="earlier"
                elif fault == "cpu":
                    detail["participant"]["agent_thread_cpu_ns"]=300_000_000
                else:
                    detail["participant"]["frame"]=8
                report = missed_decision_budget([before, after])
                self.assertEqual((report["missed"],report["measured_deadlines"]),(2,0))
                self.assertIn("unavailable", report["replies"][0])

    def test_an_already_rendered_turn_is_excluded_from_the_clock_budget(self):
        before, after = gap()
        after["previous"]["run_frame"] = 9
        after["preceding_gap_clock"]["accounting"] = following_gap(before, after)["accounting"]
        report = missed_decision_budget([before, after])
        self.assertEqual((report["missed"], report["measured_deadlines"]), (2, 1))
        self.assertEqual([d["frame"] for d in report["replies"][0]["deadlines"]], [12])

    def test_callback_intervals_survive_when_rendering_passes_both_frames(self):
        before, after = gap()
        after["previous"]["run_frame"] = after["previous"]["received_frame"]
        after["preceding_gap_clock"]["accounting"] = following_gap(before, after)["accounting"]
        report = missed_decision_budget([before, after])
        row, = report["replies"]
        self.assertEqual((row["already_rendered"], row["wall_clock_only"], row["unresolved"]), (2, 0, 0))
        self.assertEqual(row["intervals_ns"]["elapsed_ns"], 450_000_000)
        self.assertEqual((row["deadlines"], report["measured_deadlines"]), ([], 0))

    def test_unnumbered_and_adjacent_do_not_create_end_gaps(self):
        before, after = gap()
        after["frame"]=8
        self.assertEqual(missed_decision_budget([before, after])["gaps"],0)
        after["frame"]=None
        self.assertEqual(missed_decision_budget([before, after])["gaps"],0)


if __name__ == "__main__":
    unittest.main()
