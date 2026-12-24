"""Check that adding one profiled player preserves the other camera's archive layout."""
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from record import MAZE
sys.path.insert(0, str(MAZE))
from pack_pair import RECEIPTS, digest, pack_pair, zstd_members


class ProfileArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for role in ("released", "trial"):
            folder = self.root / ("june-" + role)
            pictures = folder / "decision-pictures"
            pictures.mkdir(parents=True)
            jpeg = b"identical camera payload"
            key = sha256(jpeg).hexdigest()
            (pictures / (key + ".jpg")).write_bytes(jpeg)
            for name in RECEIPTS:
                (folder / name).write_text("{}")
            (folder / "turns.jsonl").write_text('{"frame":4,"image_sha256":"' + key + '"}\n')
        self.output = self.root / "pair.tar.zst"
        self.trial = self.root / "june-trial"

    def test_retains_each_enrolled_clock_and_legacy_layout(self):
        (self.trial / "camera-clock.json").write_text('{"session":"example"}')
        (self.trial / "notebook").mkdir()
        (self.trial / "notebook/agent-timings.jsonl").write_bytes(b"original agent clock")
        (self.trial / "decision-timings.jsonl").write_bytes(b"original join")
        pack_pair(self.root, "june", self.output)
        with zstd_members(self.output) as archive:
            payloads = {item.name: archive.extractfile(item).read() for item in archive if item.isfile()}
        self.assertEqual(payloads["june-trial/notebook/agent-timings.jsonl"], b"original agent clock")
        self.assertEqual(payloads["june-trial/decision-timings.jsonl"], b"original join")
        plain = {p.removeprefix("june-released/") for p in payloads if p.startswith("june-released/")}
        self.assertEqual({p for p in plain if not p.startswith("decision-pictures/")}, set(RECEIPTS))

    def test_missing_clock_cannot_replace_prior_archive(self):
        pack_pair(self.root, "june", self.output)
        original = digest(self.output)
        (self.trial / "camera-clock.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "Missing original profile receipt"):
            pack_pair(self.root, "june", self.output)
        self.assertEqual(digest(self.output), original)


if __name__ == "__main__":
    unittest.main()
