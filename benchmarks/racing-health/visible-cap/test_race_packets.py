import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tarfile
import unittest

from pack import pack
from race_packets import CATALOG, Recorder, restore


def observation(frame, history):
    return {
        "frame": frame,
        "elapsed_s": frame / 20,
        "image": b"current",
        "frames": [(frame / 20, b"current")],
        "history": history,
        "info": {"remaining_s": 60 - frame / 20, "fps": 20},
        "held": {"keys": []},
        "program": [],
        "last_action": {},
        "program_left_s": frame / 100,
    }


class RacePacketTests(unittest.TestCase):
    def test_changes_survive_disk_roundtrip_and_history_is_in_the_archive(self):
        recorder = Recorder()
        catalog = [{"name": "skip", "description": "Wait", "parameters": {}}]
        first = observation(4, [])
        second = observation(12, [(0.4, b"older-only")])
        recorder.observe(first, catalog)
        recorder.observe(second, catalog)
        catalog[0]["description"] = "Wait once"
        recorder.observe(observation(16, []), catalog)
        self.assertEqual(recorder.rows[0][CATALOG][0]["description"], "Wait")
        self.assertNotIn(CATALOG, recorder.rows[1])
        self.assertEqual(recorder.rows[2][CATALOG], catalog)
        with TemporaryDirectory() as temp:
            root = Path(temp)
            game = root / "course"
            pictures = game / "pictures"
            pictures.mkdir(parents=True)
            for key, data in recorder.pictures.items():
                (pictures / (key + ".jpg")).write_bytes(data)
            for name in (
                "practice.json",
                "gga_run_details.json",
                "turns.jsonl",
                "submission.parquet",
                "last-hud.jpg",
                "last-hud.json",
            ):
                (game / name).touch()
            (game / "packets.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in recorder.rows)
            )
            archive = root / "evidence.tar.xz"
            pack(root, archive, ["course"])
            with tarfile.open(archive) as bundle:
                rows = [
                    json.loads(line)
                    for line in bundle.extractfile("course/packets.jsonl")
                ]

                def jpeg(key):
                    return bundle.extractfile("pictures/" + key + ".jpg").read()

                self.assertEqual(restore(rows[1], rows[0][CATALOG], jpeg), second)
                rows[1]["info"]["remaining_s"] = first["info"]["remaining_s"]
                with self.assertRaisesRegex(ValueError, "differs"):
                    restore(rows[1], rows[0][CATALOG], jpeg)

    def test_opening_only_record_is_identified(self):
        with self.assertRaisesRegex(ValueError, "did not retain"):
            restore({"frame": 4, "image": "old"}, [], lambda key: b"old")


if __name__ == "__main__":
    unittest.main()
