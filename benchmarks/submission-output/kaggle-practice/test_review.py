"""Use the original archived organizer outputs to check how short games are counted."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from review import HERE, audit_file, clocks, inspect, read


class PracticeClocks(unittest.TestCase):
    def test_interrupted_game_keeps_its_observations_without_receiving_game_credit(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            game = folder / "circuit/games/off_line"
            (game / "camera").mkdir(parents=True)
            pic = b"camera sample for the digest check"
            (game / "camera/00008.jpg").write_bytes(pic)
            rows = [{"frame": frame, "seconds": frame / 20, "image_sha256": sha256(pic).hexdigest(),
                     "image_bytes": len(pic)} for frame in (4, 8, 12, 16)]
            (game / "turns.jsonl").write_bytes(
                b"".join(json.dumps(t).encode() + b"\n" for t in rows) + b'{"frame":20')
            machine = dict(selected="test", notebook="book", source="source", status="playing")
            (folder / "machine.json").write_text(json.dumps(machine))
            report = inspect(folder, {**machine, "archive_sha256": "test", "archive_bytes": 1},
                             {**machine, "version": 1})
            self.assertEqual(report["games"], [])
            self.assertEqual(report["qualified_games"], 0)
            self.assertEqual(report["missing_outputs"], ["gga_run_details.json", "submission.parquet"])
            attempt, = report["observed_attempts"]["off_line"]
            self.assertEqual((attempt["callback_rows"], attempt["last_observed_s"]), (4, .8))
            self.assertEqual((attempt["verified_samples"], attempt["missing_samples"]), (1, 1))
            self.assertEqual(attempt["pictured_seconds"], [.4])
            self.assertEqual(attempt["unfinished_row_bytes"], len(b'{"frame":20'))

    def test_scheduled_decisions_remain_in_the_denominator_after_a_wall_cutoff(self):
        baseline = HERE.parents[1] / "racing-health/next-program-clearance/stock-clock"
        published = read(baseline / "native.json")
        registry = HERE.parent / "public-roster/games.json"
        for architecture, receipt in published.items():
            with self.subTest(architecture=architecture), TemporaryDirectory() as temp:
                directory = Path(temp)
                with ZipFile(baseline / f"stock-{architecture}.zip") as original:
                    for filename in ("gga_run_details.json", "submission.parquet"):
                        (directory / filename).write_bytes(original.read("raw/gateway/" + filename))
                    (directory / "server.log").write_bytes(original.read("raw/participant/process.log"))
                audit = audit_file(directory / "submission.parquet", registry=registry,
                                   participant_log=directory / "server.log")
                episodes = {g["game_id"]: g for g in read(directory / "gga_run_details.json")["per_game_results"]}
                reference = {g["game"]: g for g in receipt["games"]}
                self.assertTrue(audit["participant"]["clean"])
                passed = []
                for row in audit["games"]:
                    game = row["game_id"]
                    result = clocks(row, episodes[game], True)
                    old = reference[game]["selected"]
                    self.assertEqual((result["seconds"], result["drawn"], result["applied"], result["scheduled"]),
                                     (old["game_s"], old["drawn_frames"], old["applied_replies"], 2999))
                    self.assertEqual(result["delivery"], reference[game]["delivery"])
                    self.assertEqual(result["clock_budget"], old["clock"])
                    if result["problems"]:
                        self.assertLess(result["applied"], 2999 * 0.99)
                        self.assertLess(result["seconds"], 600)
                    else:
                        passed.append(game)
                self.assertEqual(passed, ["off_line"])


if __name__ == "__main__":
    unittest.main()
