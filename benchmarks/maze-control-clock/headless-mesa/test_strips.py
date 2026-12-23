from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from strips import write_strips


class StripArchiveTests(unittest.TestCase):
    def test_missing_decision_keeps_the_previous_archive(self):
        with TemporaryDirectory() as location:
            folder = Path(location)
            output = folder / "score.zip"
            output.write_bytes(b"previous archive")
            (folder / "practice.json").write_text('{"steps":1}')
            (folder / "turns.jsonl").write_text('{"image_sha256":"missing"}\n')
            with self.assertRaisesRegex(ValueError, "incomplete"):
                with write_strips(folder, output, folder):
                    pass
            self.assertEqual(output.read_bytes(), b"previous archive")
            self.assertEqual(sorted(path.name for path in folder.iterdir()), ["practice.json", "score.zip", "turns.jsonl"])

    def test_interrupted_game_creates_no_archive(self):
        with TemporaryDirectory() as location:
            folder = Path(location)
            with self.assertRaises(InterruptedError):
                with write_strips(folder, folder / "score.zip", folder):
                    raise InterruptedError
            self.assertEqual(list(folder.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
