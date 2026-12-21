from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from build import checksum, materialize


class LocalPreviews(unittest.TestCase):
    def test_cold_warm_replacement_and_damage(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            cache = root / "cache"
            cache.mkdir()
            source = root / "sample.mp4"

            def film(color):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                                f"color={color}:size=32x32:rate=4:duration=1",
                                "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)], check=True)

            def run(name):
                out = root / name
                (out / "recordings").mkdir(parents=True)
                (out / "posters").mkdir()
                record = dict(id="example", name=source.name, file=source, sha256=checksum(source))
                hit = materialize(record, out, cache)
                self.assertEqual((out / record["url"]).read_bytes(), source.read_bytes())
                return hit, record["duration"], (out / record["poster"]).read_bytes()

            film("red")
            hit, seconds, poster = run("first")
            self.assertFalse(hit)
            with patch("build.cmd", side_effect=AssertionError("Warm preview launched a media tool")):
                self.assertEqual(run("unchanged"), (True, seconds, poster))
            entry, = cache.iterdir()
            data = entry.read_bytes()
            entry.write_bytes(data[:32] + bytes(8) + data[40:])
            self.assertEqual(run("damaged"), (False, seconds, poster))
            self.assertEqual(entry.read_bytes(), data)
            entry.unlink()
            self.assertEqual(run("missing"), (False, seconds, poster))
            film("blue")
            hit, _, replacement = run("changed")
            self.assertFalse(hit)
            self.assertNotEqual(replacement, poster)

    def test_browser_conversion_still_runs(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "example.mov"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "color=blue:size=32x32:rate=4:duration=1", "-c:v", "mpeg4", str(source)], check=True)
            cache = root / "cache"
            cache.mkdir()
            for name in ("first", "second"):
                out = root / name
                (out / "recordings").mkdir(parents=True)
                (out / "posters").mkdir()
                record = dict(id="example", file=source, name=source.name, sha256=checksum(source))
                self.assertFalse(materialize(record, out, cache))
                self.assertTrue(record["url"].endswith("-browser.mp4"))
                self.assertTrue((out / record["url"]).is_file())
            self.assertEqual(list(cache.iterdir()), [])
