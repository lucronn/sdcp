import errno
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from practice_opening_storage import opening_storage, share_opening


class OpeningStorageTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name) / "opening"
        self.folder.mkdir()
        self.frames = [self.folder / f"{frame:05d}.jpg" for frame in (4, 8, 12)]
        for frame, data in zip(self.frames, (b"first", b"other", b"first"), strict=True):
            frame.write_bytes(data)
        self.journal(self.folder, self.frames)

    def journal(self, folder, frames):
        rows = [dict(seconds=i / 5, frame=int(p.stem), image_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                for i, p in enumerate(frames, 1)]
        (folder.parent / "turns.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))

    def test_nonconsecutive_repeat_preserves_paths_and_is_idempotent(self):
        first, different, repeated = self.frames
        one = share_opening(self.folder)
        self.assertEqual((one["frames"], one["logical_jpeg_bytes"], one["linked"]), (3, 15, 1))
        self.assertTrue(first.samefile(repeated))
        self.assertFalse(first.samefile(different))
        self.assertEqual([p.read_bytes() for p in self.frames], [b"first", b"other", b"first"])
        two = share_opening(self.folder)
        self.assertEqual(two["linked"], 0)
        self.assertEqual(two["allocated_before"], one["allocated_after"])
        self.assertEqual(two["allocated_before"], two["allocated_after"])

    def test_hash_match_requires_equal_bytes(self):
        with patch("practice_opening_storage.hashlib.sha256") as hash_bytes:
            hash_bytes.return_value.hexdigest.return_value = "collision"
            self.journal(self.folder, self.frames)
            receipt = share_opening(self.folder)
        self.assertEqual(receipt["linked"], 1)
        self.assertEqual(self.frames[1].read_bytes(), b"other")

    def test_unsupported_links_retain_each_original(self):
        for number in {errno.ENOTSUP, errno.EOPNOTSUPP}:
            with self.subTest(number=number), patch("practice_opening_storage.os.link",
                                                     side_effect=OSError(number, "unsupported")):
                receipt = share_opening(self.folder)
            self.assertEqual((receipt["linked"], receipt["link_unavailable"]), (0, 1))
            self.assertEqual(receipt["allocated_after"], receipt["allocated_before"])
            self.assertFalse(self.frames[0].samefile(self.frames[2]))

    def test_replace_error_preserves_names_and_contents(self):
        with patch("practice_opening_storage.os.replace", side_effect=OSError(errno.ENOSPC, "full")):
            with self.assertRaises(OSError):
                share_opening(self.folder)
        self.assertEqual(sorted(self.folder.iterdir()), self.frames)
        self.assertFalse(self.frames[0].samefile(self.frames[2]))
        self.assertEqual(self.frames[2].read_bytes(), b"first")

    def test_retry_has_its_own_files(self):
        run = self.folder.parent
        retry = run / "retry"
        (retry / "opening").mkdir(parents=True)
        repeated = retry / "opening" / "00004.jpg"
        repeated.write_bytes(b"first")
        self.journal(retry / "opening", [repeated])
        report = opening_storage(run, retry)
        self.assertEqual(set(report), {"first", "retry"})
        self.assertEqual(report["retry"]["linked"], 0)
        self.assertFalse(self.frames[0].samefile(repeated))

    def test_frame_symlink_is_rejected_before_any_change(self):
        alias = self.folder / "00016.jpg"
        alias.symlink_to(self.frames[0])
        self.journal(self.folder, [*self.frames, alias])
        with self.assertRaises(ValueError):
            share_opening(self.folder)
        self.assertFalse(self.frames[0].samefile(self.frames[2]))
        self.assertTrue(alias.is_symlink())

    def test_missing_or_corrupt_delivered_frame_is_detected(self):
        self.frames[1].unlink()
        with self.assertRaisesRegex(ValueError, "names"):
            share_opening(self.folder)
        self.frames[1].write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "delivered hash"):
            share_opening(self.folder)
