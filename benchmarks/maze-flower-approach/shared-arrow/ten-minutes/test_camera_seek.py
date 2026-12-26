from hashlib import sha256
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from camera_seek import indexed_writer, read_table
from camera_stream import frame_at, frames, legacy_writer


class IndexedCamera(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "camera.zst"
        self.photos = [b"\xff\xd8" + bytes([i]) * 1000 + b"\xff\xd9" for i in range(1, 8)]
        self.rows = [dict(frame=i*4, image_bytes=len(p), image_sha256=sha256(p).hexdigest())
                     for i,p in enumerate(self.photos, 1)]

    def record(self, sink):
        with sink as stream:
            for p in self.photos:
                self.assertEqual(stream.write(p), len(p))

    def test_seek_every_position_legacy_and_indexed(self):
        for indexed in (False, True):
            with self.subTest(indexed=indexed):
                self.record(indexed_writer(self.path, block_bytes=2500) if indexed else legacy_writer(self.path))
                with self.path.open("rb") as source:
                    table = read_table(source)
                self.assertEqual(len(table) if table else 0, 4 if indexed else 0)
                for r,p in zip(self.rows, self.photos, strict=True):
                    self.assertEqual(frame_at(self.path, iter(self.rows), r["frame"]), (r,p))
                self.assertEqual(list(frames(self.path, self.rows)), list(zip(self.rows,self.photos)))
                with self.assertRaises(ValueError):
                    frame_at(self.path, iter(self.rows), 3)
                self.path.unlink()

    def test_invalid_index_or_target_and_exclusive_write(self):
        self.record(indexed_writer(self.path, block_bytes=2500))
        with self.assertRaises(FileExistsError):
            self.record(indexed_writer(self.path))
        altered = [*self.rows[:-1], {**self.rows[-1], "image_sha256": self.rows[0]["image_sha256"]}]
        with self.assertRaises(ValueError):
            frame_at(self.path, iter(altered), self.rows[-1]["frame"])
        with self.assertRaises(ValueError):
            frame_at(self.path, iter(self.rows[:-1]), self.rows[0]["frame"])
        data = self.path.read_bytes()
        for index in (-1, -14, -19):
            with self.subTest(index=index):
                tampered = bytearray(data)
                tampered[index] ^= 1
                self.path.write_bytes(tampered)
                with self.assertRaises(ValueError):
                    frame_at(self.path, iter(self.rows), 4)

    def test_sequential_reader_uses_the_open_file_for_linked_recordings(self):
        self.record(legacy_writer(self.path))
        link = self.path.with_name("linked.zst")
        link.symlink_to(self.path)
        self.assertEqual(list(frames(link, self.rows)), list(zip(self.rows, self.photos)))
        self.assertEqual(frame_at(link, iter(self.rows), 12)[1], self.photos[2])

    def test_damage_outside_requested_block_is_reported_by_full_audit(self):
        self.record(indexed_writer(self.path, block_bytes=2500))
        with self.path.open("rb") as source:
            table = read_table(source)
        data = bytearray(self.path.read_bytes())
        data[sum(p for p,_ in table)-1] ^= 1
        self.path.write_bytes(data)
        self.assertEqual(frame_at(self.path, iter(self.rows), 4)[1], self.photos[0])
        with self.assertRaises(ValueError):
            frame_at(self.path, iter(self.rows), self.rows[-1]["frame"])
        with self.assertRaises(ValueError):
            list(frames(self.path, self.rows))

    def test_fallback_with_only_the_zstd_executable(self):
        self.record(indexed_writer(self.path, block_bytes=2500))
        with patch("camera_seek.block_decoder", return_value=None):
            self.assertEqual(frame_at(self.path, self.rows, 24)[1], self.photos[5])
            data = bytearray(self.path.read_bytes())
            with self.path.open("rb") as source:
                first_packed = read_table(source)[0][0]
            data[first_packed - 1] ^= 1
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                frame_at(self.path, self.rows, 4)

    def test_interrupted_clock_keeps_completed_inputs(self):
        with self.assertRaisesRegex(RuntimeError, "clock stopped"):
            with indexed_writer(self.path) as src:
                src.write(self.photos[0])
                raise RuntimeError("clock stopped")
        self.assertEqual(frame_at(self.path, self.rows[:1], 4)[1], self.photos[0])

    def test_initial_failure_preserves_cause(self):
        with self.assertRaisesRegex(RuntimeError, "no camera"):
            with indexed_writer(self.path):
                raise RuntimeError("no camera")
