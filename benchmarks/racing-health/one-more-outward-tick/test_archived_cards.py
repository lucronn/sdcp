"""Exercise role-specific journals and linked original pictures in streamed tar files."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from archived_cards import archived_cards


def jpeg(color):
    data = BytesIO()
    Image.new("RGB", (640, 640), color).save(data, format="JPEG")
    return data.getvalue()


def journal(key, scenes):
    return b"".join(
        (json.dumps(dict(frame=4 * n, race_screen=s, image_sha256=key)) + "\n").encode()
        for n, s in enumerate(scenes, 1)
    )


class ArchivedCardsTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "race.tar.zst"
        self.image = jpeg("#509acf")
        self.key = sha256(self.image).hexdigest()
        self.release = "road-release/pictures/" + self.key + ".jpg"
        self.trial = "road-trial/pictures/" + self.key + ".jpg"
        self.turns = journal(self.key, ["menu", "racing", "menu", "menu", "racing", "menu"])
        self.logs = [("road-release/turns.jsonl", self.turns), ("road-trial/turns.jsonl", self.turns)]

    def archive(self, files):
        packed = BytesIO()
        with tarfile.open(fileobj=packed, mode="w") as stream:
            for name, value in files:
                member = tarfile.TarInfo("./" + name)
                if isinstance(value, str):
                    member.type = tarfile.LNKTYPE
                    member.linkname = "./" + value
                    stream.addfile(member)
                else:
                    member.size = len(value)
                    stream.addfile(member, BytesIO(value))
        raw = subprocess.check_output(["zstd", "-qc"], input=packed.getvalue())
        self.path.write_bytes(raw)
        return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())

    def read(self, members):
        return archived_cards(self.archive(members), self.path, "road")

    def test_chained_links_across_roles_and_a_shared_journal(self):
        rows = self.read([
            ("original.jpg", self.image), (self.trial, "original.jpg"), (self.release, self.trial),
            self.logs[0], ("road-trial/turns.jsonl", "road-release/turns.jsonl"),
        ])
        with Image.open(BytesIO(self.image)) as image:
            pixels = image.convert("RGB").crop((236, 232, 426, 267)).tobytes()
        for role in ("release", "trial"):
            self.assertEqual([r["frame"] for r, _ in rows[role]], [12, 24])
            for row, crop in rows[role]:
                self.assertEqual((row["image"], row["score_crop"]), (self.key, sha256(pixels).hexdigest()))
                self.assertEqual(crop.tobytes(), pixels)

    def test_no_return_to_menu_needs_no_picture(self):
        log = journal(self.key, ["menu", "menu", "racing", "racing"])
        result = self.read([(name, log) for name, _ in self.logs])
        self.assertEqual(result, {"release": [], "trial": []})

    def test_other_role_cannot_supply_a_missing_member(self):
        with self.assertRaisesRegex(ValueError, "Missing original archive member"):
            self.read(self.logs + [(self.release, self.image)])

    def test_wrong_picture_bytes_fail(self):
        with self.assertRaisesRegex(ValueError, "Wrong original score picture"):
            self.read(self.logs + [(self.release, jpeg("black")), (self.trial, self.release)])

    def test_link_cycle_and_missing_journal_fail(self):
        with self.assertRaisesRegex(ValueError, "Cycle"):
            self.read(self.logs + [(self.release, self.trial), (self.trial, self.release)])
        with self.assertRaisesRegex(ValueError, "Missing original archive member"):
            self.read(self.logs[:1])

    def test_manifest_and_truncated_compression_fail(self):
        entry = self.archive(self.logs)
        invalid = {**entry, "sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "differs from its manifest"):
            archived_cards(invalid, self.path, "road")
        raw = self.path.read_bytes()[:-12]
        self.path.write_bytes(raw)
        with self.assertRaises((tarfile.TarError, ValueError)):
            archived_cards(dict(bytes=len(raw), sha256=sha256(raw).hexdigest()), self.path, "road")


if __name__ == "__main__":
    unittest.main()
