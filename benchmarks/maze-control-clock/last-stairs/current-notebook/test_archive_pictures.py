"""Corrupt or absent originals in one camera must fail even when its opponent has a valid copy."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import subprocess
import tarfile

from audit_archive import read_pictures


class ArchivePictureTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.jpeg = b"originally delivered bytes"
        self.key = sha256(self.jpeg).hexdigest()
        self.games = ["maze-released", "maze-trial"]
        self.required = {game: {self.key} for game in self.games}
        for game in self.games:
            (self.work / game / "decision-pictures").mkdir(parents=True)
        self.paths = [game + "/decision-pictures/" + self.key + ".jpg" for game in self.games]

    def archive(self, entries):
        path = self.work / "cameras.tar"
        with tarfile.open(path, "w") as tar:
            for name, content in entries:
                item = tarfile.TarInfo(name)
                if isinstance(content, bytes):
                    item.size = len(content)
                    tar.addfile(item, BytesIO(content))
                else:
                    item.type, item.linkname = tarfile.LNKTYPE, content
                    tar.addfile(item)
        subprocess.run(["zstd", "-q", path], check=True)
        return path.with_suffix(".tar.zst")

    def read(self, entries):
        archive = self.archive(entries)
        with patch("audit_archive.score_panel", return_value=None), patch("audit_archive.read_panel", return_value=None):
            return read_pictures(archive, self.work, self.required)

    def test_shared_original_keeps_both_camera_paths(self):
        first, second = self.paths
        scores, storage = self.read([(first, self.jpeg), (second, first)])
        self.assertEqual(set(scores), set(self.games))
        self.assertEqual(storage["camera_paths"], 2)
        self.assertEqual(storage["distinct_original_pictures"], 1)
        self.assertEqual((self.work / first).read_bytes(), (self.work / second).read_bytes())

    def test_opponent_copy_does_not_prove_missing_camera_path(self):
        with self.assertRaisesRegex(ValueError, "Missing pictured evidence"):
            self.read([(self.paths[0], self.jpeg)])

    def test_incorrect_bytes_in_second_camera_are_detected(self):
        with self.assertRaisesRegex(ValueError, "Damaged game picture"):
            self.read([(self.paths[0], self.jpeg), (self.paths[1], b"changed")])

    def test_link_to_absent_original_is_detected(self):
        with self.assertRaisesRegex(ValueError, "Invalid shared camera link"):
            self.read([(self.paths[0], self.jpeg), (self.paths[1], "other/unknown.jpg")])
