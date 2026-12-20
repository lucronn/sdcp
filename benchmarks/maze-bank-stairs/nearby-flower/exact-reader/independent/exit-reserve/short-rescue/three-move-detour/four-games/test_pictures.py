"""A received buy key alone must not verify a purchase."""
from hashlib import sha256
import json
from pathlib import Path
import tarfile
import unittest

from pictures import reread

HERE = Path(__file__).resolve().parent


class PurchaseEvidence(unittest.TestCase):
    def test_no_purchase_when_the_stone_counter_stays_put(self):
        prefix = "games/cavebots/"
        with tarfile.open(HERE / "mac/ordinary.tar.xz") as archive:
            files = {m.name: archive.extractfile(m).read() for m in archive if m.name.startswith(prefix)}
        turns = {r["frame"]: r for r in map(json.loads, files[prefix + "turns.jsonl"].splitlines())}
        episode = json.loads(files[prefix + "practice.json"])
        purchase = episode["cave_builds"]["verified"][0]
        offer = turns[purchase["frame"]]["cave_build_offer"]
        earlier = files[prefix + offer["image"]]
        files[prefix + purchase["image"]] = earlier
        turns[purchase["observed_frame"]]["image_sha256"] = sha256(earlier).hexdigest()
        with self.assertRaisesRegex(ValueError, "Stone counter disagrees"):
            reread("cavebots", files, turns, {"last_scene": "battle"})


if __name__ == "__main__":
    unittest.main()
