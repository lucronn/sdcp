"""Check qualification boundaries using disposable copies of the Linux receipts."""

import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest

from verify import HERE, ROSTER, games, read


class StockQualificationTest(unittest.TestCase):
    def test_per_game_threshold_and_successful_replay(self):
        with TemporaryDirectory() as temporary:
            folder = Path(temporary) / "run"
            copytree(HERE / "linux", folder)
            path = folder / "gateway/gga_run_details.json"
            detail = read(path)
            race = next(g for g in detail["per_game_results"] if g["game_id"] == "off_line")
            registry = read(ROSTER / "games.json")
            for replies, passes in ((148, True), (147, False)):
                with self.subTest(replies=replies):
                    race["steps"] = replies
                    race["cadence_stats"]["replies"] = replies
                    path.write_text(json.dumps(detail))
                    report = games(folder, registry, 0.5)
                    self.assertEqual(report["qualified"], passes)
                    self.assertEqual(report["games"][0]["applied_replies"], replies)

            race["steps"] = race["cadence_stats"]["replies"] = 149
            race["first_attempt"] = {"status": "crashed", "score": None}
            path.write_text(json.dumps(detail))
            report = games(folder, registry, 0.5)
            self.assertFalse(report["qualified"])
            self.assertTrue(report["games"][0]["game_retry"])


if __name__ == "__main__":
    unittest.main()
