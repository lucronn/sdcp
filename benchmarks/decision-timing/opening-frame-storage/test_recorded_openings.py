import hashlib
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from practice_opening_storage import share_opening


class RecordedOpenings(unittest.TestCase):
    def test_real_frames_can_be_linked_and_replayed_on_this_filesystem(self):
        here = Path(__file__).resolve().parent
        for host in ("mac", "linux"):
            with tarfile.open(here / f"{host}.tar.xz") as source:
                files = {member.name: source.extractfile(member).read() for member in source if member.isfile()}
            for game in ("off_line", "blarglike"):
                with self.subTest(host=host, game=game), TemporaryDirectory() as temp:
                    opening = Path(temp) / "opening"
                    opening.mkdir()
                    prefix = f"linked/{game}/"
                    metadata = json.loads(files[prefix + "opening-files.json"])
                    (opening.parent / "turns.jsonl").write_bytes(files[prefix + "turns.jsonl"])
                    for name, item in metadata.items():
                        (opening / name).write_bytes(files[f"pictures/{item['sha256']}.jpg"])
                    expected = {name: item["sha256"] for name, item in metadata.items()}
                    measured = share_opening(opening)
                    self.assertEqual(measured["linked"], len(expected) - len(set(expected.values())))
                    self.assertEqual(expected, {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                                for p in opening.glob("*.jpg")})
                    self.assertEqual(share_opening(opening)["linked"], 0)
