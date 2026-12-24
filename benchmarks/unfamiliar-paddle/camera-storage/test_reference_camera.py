"""File-level regressions for reference-backed camera recording."""
import errno
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_storage import PictureRecorder, packet


class ReferenceCameraTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.reference = self.root/"earlier"
        self.reference.mkdir()
        self.jpeg = b"camera bytes"
        self.name = sha256(self.jpeg).hexdigest()+".jpg"

    def capture(self):
        new = self.root/"new"
        new.mkdir()
        recorder = PictureRecorder(new,reference=self.reference)
        recorder.observe(packet(1,self.jpeg))
        recorder.finish()
        self.assertEqual(list(recorder.directory.iterdir()),[recorder.directory/self.name])
        self.assertEqual((recorder.directory/self.name).read_bytes(),self.jpeg)
        return recorder.directory/self.name,json.loads((new/"camera-storage.json").read_bytes())

    def test_same_inode_and_independent_removal(self):
        old = self.reference/self.name
        old.write_bytes(self.jpeg)
        new,stats = self.capture()
        self.assertTrue(old.samefile(new))
        self.assertEqual(stats,dict(unique_files=1,shared_files=1,shared_bytes=len(self.jpeg)))
        shutil.rmtree(self.reference)
        self.assertEqual(new.read_bytes(),self.jpeg)

    def test_different_bytes_under_same_name_preserve_both_files(self):
        old = self.reference/self.name
        other = b"x"*len(self.jpeg)
        old.write_bytes(other)
        new,stats = self.capture()
        self.assertEqual(old.read_bytes(),other)
        self.assertFalse(old.samefile(new))
        self.assertEqual(stats["shared_files"],0)

    def test_symlink_to_identical_picture_falls_back(self):
        original = self.root/"original"
        original.write_bytes(self.jpeg)
        (self.reference/self.name).symlink_to(original)
        new,stats = self.capture()
        self.assertFalse(original.samefile(new))
        self.assertFalse(new.is_symlink())
        self.assertEqual(stats["shared_files"],0)

    def test_missing_reference_writes_normally(self):
        _,stats = self.capture()
        self.assertEqual(stats["shared_files"],0)

    def test_reference_is_replaced_after_linking(self):
        source = self.reference/self.name
        source.write_bytes(self.jpeg)
        wrong = b"x"*len(self.jpeg)
        real_link = os.link

        def replace_source_after_link(src, dst, **kwargs):
            real_link(src, dst, **kwargs)
            source.unlink()
            source.write_bytes(wrong)

        with patch("os.link", side_effect=replace_source_after_link):
            new, stats = self.capture()
        self.assertEqual(stats["shared_files"],1)
        self.assertEqual(new.read_bytes(),self.jpeg)
        self.assertEqual(source.read_bytes(),wrong)
        self.assertFalse(source.samefile(new))

    def test_unreadable_link_falls_back_without_publishing_it(self):
        source = self.reference/self.name
        source.write_bytes(self.jpeg)
        original_read = Path.read_bytes

        def cannot_read_pending(path):
            if path.suffix == ".link":
                raise PermissionError("Read denied")
            return original_read(path)

        with patch.object(Path,"read_bytes",cannot_read_pending):
            new,stats = self.capture()
        self.assertFalse(source.samefile(new))
        self.assertEqual(stats["shared_bytes"],0)

    def test_cross_device_and_denied_links_write_normally(self):
        (self.reference/self.name).write_bytes(self.jpeg)
        for code in (errno.EXDEV,errno.EACCES):
            with self.subTest(code=code),patch("os.link",side_effect=OSError(code,"unavailable")):
                new,stats = self.capture()
                self.assertFalse(new.samefile(self.reference/self.name))
                self.assertEqual(stats["shared_files"],0)
            shutil.rmtree(self.root/"new")
