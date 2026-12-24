"""Use the original archived organizer outputs to check how short games are counted."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from review import HERE, audit_file, clocks, read


class PracticeClocks(unittest.TestCase):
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
                reference = {g["game"]: g["selected"] for g in receipt["games"]}
                self.assertTrue(audit["participant"]["clean"])
                passed = []
                for row in audit["games"]:
                    game = row["game_id"]
                    result = clocks(row, episodes[game], True)
                    old = reference[game]
                    self.assertEqual((result["seconds"], result["drawn"], result["applied"], result["scheduled"]),
                                     (old["game_s"], old["drawn_frames"], old["applied_replies"], 2999))
                    if result["problems"]:
                        self.assertLess(result["applied"], 2999 * 0.99)
                        self.assertLess(result["seconds"], 600)
                    else:
                        passed.append(game)
                self.assertEqual(passed, ["off_line"])


if __name__ == "__main__":
    unittest.main()
