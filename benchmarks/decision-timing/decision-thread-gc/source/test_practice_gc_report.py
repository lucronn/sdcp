import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from practice_gc_report import report


class CollectionReportTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run = Path(tmp.name)
        (self.run / "notebook").mkdir()
        self.log = self.run / "notebook/decision-gc.jsonl"
        self.rows = []
        episodes = []
        for i, game in enumerate(("maze", "race")):
            folder = self.run / game
            folder.mkdir()
            episodes.append(dict(game=game, steps=1, evidence_directory=game))
            clock = dict(session="session", start_ns=1000*i, end_ns=1000*i+300)
            row = dict(frame=4, seconds=.2, ok=True)
            timing = dict(**row, agent_clock=clock, agent_thread_cpu_ns=100, agent_wall_ns=300, relay_ms=.001)
            (folder / "decision-timings.jsonl").write_text(json.dumps(timing) + "\n")
            self.rows.append(dict(**row, **clock, intervals=[]))
        (self.run / "practice.json").write_text(json.dumps({"episodes": episodes}))

    def write(self):
        self.log.write_text("".join(json.dumps(r) + "\n" for r in self.rows))

    def test_explicit_zero_and_repeated_frames(self):
        self.rows.reverse()
        self.write()
        self.assertEqual([r["game"] for r in report(self.run)], ["maze", "race"])
        self.assertEqual(report(self.run, "race", 4)[0]["collection_cpu_ms"], 0)

    def test_missing_duplicate_extra_and_misattributed_data(self):
        original = self.rows
        for rows in (original[:1], [*original, original[0]], [*original, dict(original[0], session="extra")],
                     [dict(original[0], frame=12), original[1]]):
            with self.subTest(rows=rows):
                self.rows = rows
                self.write()
                with self.assertRaises(ValueError):
                    report(self.run, "maze", 4)

    def test_bad_interval_and_cpu_are_rejected(self):
        for end, cpu in ((301, 10), (250, 101)):
            with self.subTest(end=end, cpu=cpu):
                self.rows[0]["intervals"] = [dict(start_ns=10, end_ns=end, thread_cpu_ns=cpu,
                                                 collected=0, uncollectable=0, generation=2)]
                self.write()
                with self.assertRaises(ValueError):
                    report(self.run)
