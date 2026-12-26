import gzip
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from camera_stream import frames, writer


class DecisionCameras(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "records/october-trial"
        rows = list(
            map(json.loads, gzip.decompress((root / "turns.jsonl.gz").read_bytes()).splitlines())
        )
        peak = json.loads((root / "practice.json").read_bytes())["practice_score"]["picture"]["frame"]
        self.rows = [rows[0], next(row for row in rows if row["frame"] == peak)]
        self.photos = [(root / (row["image_sha256"] + ".jpg")).read_bytes() for row in self.rows]
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "decisions.zst"

    def store(self, pictures):
        with writer(self.path) as target:
            for photo in pictures:
                target.write(photo)

    def test_original_bytes_and_order(self):
        self.store(self.photos)
        self.assertEqual(
            list(frames(self.path, self.rows)), list(zip(self.rows, self.photos, strict=True))
        )

    def test_substituted_camera(self):
        self.store(self.photos)
        rows = [self.rows[0], {**self.rows[1], "image_sha256": self.rows[0]["image_sha256"]}]
        with self.assertRaises(ValueError):
            list(frames(self.path, rows))

    def test_extra_camera(self):
        self.store(self.photos)
        with self.assertRaises(ValueError):
            list(frames(self.path, self.rows[:1]))

    def test_short_stream(self):
        self.store(self.photos[:1])
        with self.assertRaises(ValueError):
            list(frames(self.path, self.rows))

    def test_damaged_compressed_stream(self):
        self.store(self.photos)
        packed = bytearray(self.path.read_bytes())
        packed[-1] ^= 1
        self.path.write_bytes(packed)
        with self.assertRaises(ValueError):
            list(frames(self.path, self.rows))

    def test_duplicate_decision(self):
        self.store(self.photos)
        with self.assertRaises(ValueError):
            list(frames(self.path, [self.rows[0], self.rows[0]]))
