"""Exercise refusal cases on copies of the real delayed Ubuntu camera."""

from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from common import PAIRED, RUN, games, read


def check(root, kit):
    sys.path.insert(0, str(kit))
    from camera_replay import camera_turns, verified_pictures
    from kaggle_evaluation.core.relay import Client

    serialize = Client().serialize_request
    base = root / "paired/serif/records/serif/trial"
    results = {}

    @contextmanager
    def copy():
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "trial"
            shutil.copytree(base, folder)
            yield folder

    def expect(name, operation, kind, contains=None):
        try:
            operation()
        except kind as exc:
            if contains and contains not in str(exc):
                raise
            results[name] = dict(rejected=True, error=type(exc).__name__)
        else:
            raise AssertionError(f"Accepted {name}")

    with copy() as folder:
        path = folder / "camera-requests.jsonl"
        rows = [json.loads(line) for line in path.read_bytes().splitlines()]
        assert rows[1]["frame"] == 12 and len(rows[1]["history"]) == 4
        rows[1]["history"].pop(0)
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        expect(
            "changed_wire",
            lambda: verified_pictures(folder, 20, serialize),
            ValueError,
            "Restored organizer request differs",
        )
    with copy() as folder:
        packet = read(folder / "pictures.json")[0]
        (folder / "pictures" / (packet["image"] + ".jpg")).unlink()
        expect(
            "absent_jpeg",
            lambda: verified_pictures(folder, 20, serialize),
            FileNotFoundError,
        )
    with copy() as folder:
        path = folder / "turns.jsonl"
        turns = [json.loads(line) for line in path.read_bytes().splitlines()]
        turns[1]["previous"]["run_frame"] += 1
        path.write_text("".join(json.dumps(t) + "\n" for t in turns))
        expect(
            "changed_action_receipt",
            lambda: verified_pictures(folder, 20, serialize),
            ValueError,
            "action receipt",
        )
    with copy() as folder:
        path = folder / "camera-requests.jsonl"
        rows = [json.loads(line) for line in path.read_bytes().splitlines()]
        packets = read(folder / "pictures.json")
        verified = camera_turns(folder, len(packets), serialize)
        next(verified)
        _, _, obs, tools, _ = next(verified)
        verified.close()
        different = next(
            p["image"] for p in packets if p["image"] != packets[0]["image"]
        )
        # Controlled conflicting evidence, with a valid serialization of this test request.
        rows[1]["history"].insert(0, [0.2, different])
        obs["history"].insert(
            0, (0.2, (folder / "pictures" / (different + ".jpg")).read_bytes())
        )
        wire = serialize(
            "predict", {"observation": obs, "tools": tools}
        ).SerializeToString(deterministic=True)
        from hashlib import sha256

        rows[1].update(wire_bytes=len(wire), wire_sha256=sha256(wire).hexdigest())
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        expect(
            "two_different_pictures_for_one_frame",
            lambda: verified_pictures(folder, 20, serialize),
            ValueError,
            "Conflicting pictures",
        )
    with copy() as folder:
        (folder / "camera-requests.jsonl").unlink()
        raw = games.audit_camera.registered_case(
            folder, "easy", "trial", {}, RUN["builds"](PAIRED)
        )
        assert (
            raw["completed"] is None
            and raw["unverified_frames"] == [5, 6, 7, 8]
            and raw["decisions"] == 148
        )
        results["no_request_index"] = {
            "rounds": None,
            "unverified_frames": raw["unverified_frames"],
        }
    actual = read(root / "desktop/mac-desktop-games/scored.json")["serif-duplicate"][
        "trial"
    ]["camera"]
    assert (
        actual["completed"] is None
        and actual["missing_frames"]
        and actual["frames"] < 596
    )
    results["genuine_incomplete_camera"] = dict(
        rounds=None, frames=actual["frames"], missing=actual["missing_frames"]
    )
    return results


if __name__ == "__main__":
    root, kit, out = map(lambda p: Path(p).resolve(), sys.argv[1:])
    out.write_text(json.dumps(check(root, kit), indent=2) + "\n")
