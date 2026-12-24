"""A shared camera must restore the exact bytes delivered on each side of a pair."""
from errno import EXDEV
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from capture import save_picture


class PictureStorageTests(unittest.TestCase):
    def setUp(self):
        workspace = TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.reference = self.root / "before"
        self.reference.mkdir()
        self.after = self.root / "after"

    def test_equal_bytes_share_an_inode_and_survive_reference_removal(self):
        jpeg = b"the original picture"
        key = save_picture(self.reference, jpeg)
        target = self.after / (key + ".jpg")
        source = self.reference / target.name
        self.assertEqual(key, save_picture(self.after, jpeg, self.reference))
        self.assertTrue(source.samefile(target))
        self.assertEqual(key, save_picture(self.after, jpeg, self.reference))
        source.unlink()
        self.assertEqual(jpeg, target.read_bytes())

    def test_missing_different_and_symlinked_references_write_received_bytes(self):
        for n, kind in enumerate(("absent", "different", "symlink")):
            with self.subTest(kind=kind):
                jpeg = bytes([n])
                name = sha256(jpeg).hexdigest() + ".jpg"
                prior = self.reference / name
                if kind == "different":
                    prior.write_bytes(b"different")
                elif kind == "symlink":
                    data = self.root / "data"
                    data.write_bytes(jpeg)
                    prior.symlink_to(data)
                self.assertEqual(name[:-4], save_picture(self.after, jpeg, self.reference))
                result = self.after / name
                self.assertEqual(jpeg, result.read_bytes())
                self.assertFalse(result.is_symlink())
                if prior.exists():
                    self.assertFalse(prior.samefile(result))

    def test_cross_device_link_falls_back_to_an_independent_copy(self):
        jpeg = b"another picture"
        key = save_picture(self.reference, jpeg)
        with patch.object(Path, "hardlink_to", side_effect=OSError(EXDEV, "different devices")):
            self.assertEqual(key, save_picture(self.after, jpeg, self.reference))
        target = self.after / (key + ".jpg")
        self.assertEqual(jpeg, target.read_bytes())
        self.assertFalse((self.reference / target.name).samefile(target))

    def test_failed_write_leaves_no_truncated_picture(self):
        def short_write(path, data):
            with path.open("wb") as output:
                output.write(data[:1])
            raise OSError("write failed")
        with patch.object(Path, "write_bytes", short_write), self.assertRaises(OSError):
            save_picture(self.after, b"full picture", self.reference)
        self.assertEqual(list(self.after.iterdir()), [])
