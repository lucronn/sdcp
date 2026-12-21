"""A genuine missing-font run must keep its readings and fail the release check."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from board_profile import passed_archive_criteria
from rebuild import save_report


class ArchiveGateTests(unittest.TestCase):
    def test_both_frozen_readers_as_candidates(self):
        original = json.loads(Path(__file__).with_name("hosted-board-profile.json").read_bytes())
        for role, expected in (("candidate",True), ("parent",False)):
            with self.subTest(role=role), TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
                profiles = dict(original["profiles"])
                for profile in ("minimal","ordinary"):
                    profiles["candidate-"+profile] = profiles[role+"-"+profile]
                result = dict(original, profiles=profiles, met_archive_criteria=passed_archive_criteria(profiles))
                self.assertEqual(result["met_archive_criteria"], expected)
                file = Path(tmp)/"board-profile.json"
                if expected:
                    save_report(result,file)
                else:
                    with self.assertRaises(SystemExit) as caught:
                        save_report(result,file)
                    self.assertNotIn(caught.exception.code, (0,None))
                self.assertEqual(json.loads(file.read_bytes()), result)


if __name__=="__main__":
    unittest.main()
