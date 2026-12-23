import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pack import ordered_pictures, pack


class RecordedPictures(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.game = self.root / "game"
        self.pictures = self.game / "decision-pictures"
        self.pictures.mkdir(parents=True)
        for name in ("a", "b", "c", "d"):
            (self.pictures / f"{name}.jpg").touch()

    def turns(self, frames):
        rows = [json.dumps({"frame": frame, "image_sha256": image}) for frame, image in frames]
        (self.game / "turns.jsonl").write_text("\n".join(rows))

    def test_repeat_and_final_pictures(self):
        self.turns([(4, "c"), (8, "b"), (12, "c")])
        self.assertEqual([path.stem for path in ordered_pictures(self.game, "time")], ["c", "b", "a", "d"])

    def test_out_of_order_frame(self):
        self.turns([(8, "c"), (4, "b")])
        with self.assertRaisesRegex(ValueError, "Invalid frame order"):
            ordered_pictures(self.game, "time")

    def test_missing_picture_preserves_existing_archive(self):
        self.turns([(4, "missing")])
        archive = self.root / "original.tar.zst"
        archive.write_bytes(b"previous archive")
        with self.assertRaisesRegex(ValueError, "missing picture"):
            pack(self.root, archive, ["game"], "time")
        self.assertEqual(archive.read_bytes(), b"previous archive")


if __name__ == "__main__":
    unittest.main()
