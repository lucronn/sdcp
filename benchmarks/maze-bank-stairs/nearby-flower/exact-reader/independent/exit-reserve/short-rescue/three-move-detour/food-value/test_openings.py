"""Check that a damaged or incomplete archive cannot masquerade as replay evidence."""
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import unittest

from runpy import run_path

from openings import REPLAY, read_images, tar_bytes


class OpeningArchive(unittest.TestCase):
    def verify(self, images, expected):
        data = tar_bytes(images, images)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "images.tar.zst"
            path.write_bytes(subprocess.run(["zstd", "-qc"], input=data, capture_output=True, check=True).stdout)
            return read_images(path, expected)

    def test_link_to_an_image_archive(self):
        jpeg = b"original"
        key = sha256(jpeg).hexdigest()
        with tempfile.TemporaryDirectory() as temp:
            pack = Path(temp) / "store"
            link = Path(temp) / "opening.tar.zst"
            raw = tar_bytes({key: jpeg}, [key])
            pack.write_bytes(subprocess.run(["zstd", "-qc"], input=raw, capture_output=True, check=True).stdout)
            link.symlink_to(pack)
            self.assertEqual(read_images(link, {key: len(jpeg)}), {key: jpeg})
            with run_path(str(REPLAY))["opening_archive"](link) as archive:
                self.assertEqual(archive.extractfile(key + ".jpg").read(), jpeg)

    def test_missing_member(self):
        key = sha256(b"original").hexdigest()
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.verify({}, {key: 8})

    def test_changed_bytes_with_correct_length(self):
        key = sha256(b"original").hexdigest()
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.verify({key: b"modified"}, {key: 8})


if __name__ == "__main__":
    unittest.main()
