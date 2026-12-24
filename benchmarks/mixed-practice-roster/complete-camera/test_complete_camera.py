"""Exercise ordinary capture with the organizer's actual protobuf serializer."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from kaggle_evaluation.core.relay import Client

sys.path.append(str(Path(__file__).resolve().parents[2] / "unfamiliar-paddle"))
from camera_replay import camera_turns
from play import PictureRecorder


def serialize(*args):
    return Client.serialize_request(None, *args)


class CompleteCameraTest(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def record(self):
        camera = PictureRecorder(self.root)
        tools = [{"name": "test", "description": "first"}]
        info = {"remaining_s": 20.0}
        held = {"keys": ["A"]}
        ledger, wires = [], []
        for frame in (4, 8, 12):
            if frame == 12:
                tools[0]["description"] = "changed"
            info["remaining_s"] -= 0.2
            held["keys"][0] = str(frame)
            current = bytes([frame])
            packet = dict(
                frame=frame,
                elapsed_s=frame / 20,
                image=current,
                frames=[(frame / 20, current)],
                held=held,
                info=info,
                program_left_s=0.2,
                last_action={},
                program=[],
                history=[(0.05, b"older JPEG")],
                additional_public_field={"value": frame},
            )
            request = serialize("predict", {"observation": packet, "tools": tools})
            wires.append(request.SerializeToString(deterministic=True))
            camera.observe(packet, tools, request)
            ledger.append(
                dict(
                    frame=frame,
                    seconds=frame / 20,
                    image_sha256=sha256(current).hexdigest(),
                    previous={},
                )
            )
        camera.finish()
        (self.root / "turns.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in ledger)
        )
        return wires

    def test_mutations_history_and_changed_catalog(self):
        expected = self.record()
        rows = list(camera_turns(self.root, 3, serialize))
        self.assertEqual(
            [r[4].SerializeToString(deterministic=True) for r in rows], expected
        )
        self.assertEqual(["tools" in r[1] for r in rows], [True, False, True])
        self.assertEqual(len(list((self.root / "pictures").iterdir())), 4)

    def test_edited_field_stops_before_second_request(self):
        self.record()
        index = self.root / "camera-requests.jsonl"
        contexts = [json.loads(line) for line in index.read_bytes().splitlines()]
        contexts[1]["fields"]["program_left_s"] = 0.25
        index.write_text("".join(json.dumps(c) + "\n" for c in contexts))
        turns = camera_turns(self.root, 3, serialize)
        self.assertEqual(next(turns)[0]["frame"], 4)
        with self.assertRaisesRegex(ValueError, "differs at frame 8"):
            next(turns)

    def test_missing_picture_or_legacy_index(self):
        self.record()
        (self.root / "pictures" / (sha256(b"older JPEG").hexdigest() + ".jpg")).unlink()
        with self.assertRaises(FileNotFoundError):
            next(camera_turns(self.root, 3, serialize))
        (self.root / "camera-requests.jsonl").unlink()
        with self.assertRaisesRegex(ValueError, "lacks the organizer request index"):
            next(camera_turns(self.root, 3, serialize))

    def test_rejected_capture_withholds_completed_files(self):
        camera = PictureRecorder(self.root)
        with self.assertRaises(ValueError):
            camera.observe({}, tools=[])
        with self.assertRaises(ValueError):
            camera.finish()
        self.assertFalse((self.root / "pictures.json").exists())
        self.assertFalse((self.root / "camera-requests.jsonl").exists())
