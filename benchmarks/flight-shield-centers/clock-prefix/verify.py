"""Compare the wall-capped Linux control with the same control given more wall time."""

import argparse
import json
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

ARMS = ("default", "extended")


def write(bundle, name, data):
    item = tarfile.TarInfo(name)
    item.size = len(data)
    bundle.addfile(item, BytesIO(data))


def pack(default, extended, target):
    seen = set()
    with tarfile.open(target, "x:gz", compresslevel=1) as bundle:
        count = None
        for label, folder in zip(ARMS, (default, extended), strict=True):
            receipt = (folder / "practice.json").read_bytes()
            all_rows = (folder / "turns.jsonl").read_bytes().splitlines(keepends=True)
            assert len(all_rows) == json.loads(receipt)["steps"]
            if count is None:
                count = len(all_rows)
            rows = all_rows[:count]
            write(bundle, label + "/practice.json", receipt)
            write(bundle, label + "/turns.jsonl", b"".join(rows))
            for row in map(json.loads, rows):
                key = row["image_sha256"]
                raw = (folder / "decision-pictures" / (key + ".jpg")).read_bytes()
                assert sha256(raw).hexdigest() == key and len(raw) == row["image_bytes"]
                if key not in seen:
                    write(bundle, "pictures/" + key + ".jpg", raw)
                    seen.add(key)


def measure(archive):
    with tarfile.open(archive, "r:gz") as bundle:
        index = {member.name: member for member in bundle.getmembers()}

        def read(name):
            return bundle.extractfile(index[name]).read()

        receipts = [json.loads(read(arm + "/practice.json")) for arm in ARMS]
        a, b = receipts
        for field in (
            "game",
            "seed",
            "practice_date",
            "practice_seed_salt",
            "notebook_sha256",
            "source_sha256",
            "minutes",
        ):
            assert a[field] == b[field]
        assert a["game"] == "asteroid_capitalist" and a["minutes"] == 1.5
        assert a["wall_capped_s"] is not None
        for field in ("browser", "gl_renderer", "webgl", "cpus"):
            assert a["rendering"][field] == b["rendering"][field]
        assert a["rendering"]["wall_s"] == 330 and b["rendering"]["wall_s"] == 540
        logs = [
            list(map(json.loads, read(arm + "/turns.jsonl").splitlines()))
            for arm in ARMS
        ]
        assert [len(log) for log in logs] == [a["steps"], min(a["steps"], b["steps"])]
        verified = {}
        for log in logs:
            for row in log:
                key = row["image_sha256"]
                if key not in verified:
                    data = read("pictures/" + key + ".jpg")
                    assert sha256(data).hexdigest() == key
                    verified[key] = len(data)
                assert row["image_bytes"] == verified[key]
        equal_frames = equal_pictures = equal_inputs = prefix = 0
        first_difference = None
        for left, right in zip(*logs):
            grid = (left["frame"], left["seconds"]) == (
                right["frame"],
                right["seconds"],
            )
            picture = grid and left["image_sha256"] == right["image_sha256"]
            control = grid and (left["tool"], left["params"]) == (
                right["tool"],
                right["params"],
            )
            equal_frames += grid
            equal_pictures += picture
            equal_inputs += control
            if first_difference is None:
                if picture and control:
                    prefix += 1
                else:
                    first_difference = {
                        "left_frame": left["frame"],
                        "right_frame": right["frame"],
                        "same_picture": picture,
                        "same_input": control,
                    }
        last = logs[0][prefix - 1]["seconds"] if prefix else None
        return {
            "seed": a["seed"],
            "notebook": a["notebook_sha256"],
            "clock_seconds": [r["rendering"]["wall_s"] for r in receipts],
            "completed_game_seconds": [r["game_s"] for r in receipts],
            "replies": [r["steps"] for r in receipts],
            "verified_unique_images": len(verified),
            "aligned_frames": equal_frames,
            "identical_pictures": equal_pictures,
            "identical_requests": equal_inputs,
            "identical_opening": prefix,
            "identical_through_seconds": last,
            "first_difference": first_difference,
        }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    create = commands.add_parser("pack")
    for arg in ("default", "extended", "target"):
        create.add_argument(arg, type=Path)
    check = commands.add_parser("verify")
    check.add_argument("archive", type=Path)
    check.add_argument("--check", type=Path)
    args = p.parse_args()
    if args.command == "pack":
        pack(args.default, args.extended, args.target)
    else:
        measured = measure(args.archive)
        if args.check:
            assert measured == json.loads(args.check.read_bytes())
        print(json.dumps(measured, indent=2))
