"""Replay an older game before and after filling missing optical readings from its later first attempt."""
import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

from optical_patch import compact, make_patch, restore

HERE = Path(__file__).resolve().parent
CHECK = run_path(str(HERE / "check.py"))
POINTS = CHECK["POINTS"]
REPLAY = run_path(str(HERE.parents[1] / "qualification/partial-readings/replay.py"))


def needed_images(rows):
    return {r["image_sha256"] for r in rows if r["frame"] <= 240 or r.get("maze_tiles") is None or r.get("hud") is None}


def archived_jpegs(files, needed):
    pictures = {}
    for name, data in files.items():
        if name.endswith(".jpg"):
            digest = sha256(data).hexdigest()
            if digest in needed:
                pictures[digest] = data
    return pictures


def original_pictures(board, archive, rows):
    pictures = archived_jpegs(archive, needed_images(rows))
    if board == "july":
        shared = HERE.parents[7] / "maze-startup-strip/opening-pictures.tar.gz"
        opening = {r["image_sha256"] for r in rows if r["frame"] <= 240}
        pictures.update(archived_jpegs(POINTS["load_archive"](shared), opening))
    return pictures


def pack_missing_images(board, original, dest):
    archive = POINTS["load_archive"](HERE.parents[1] / f"{board}.tar.xz")
    assert (original / "turns.jsonl").read_bytes() == archive["turns.jsonl"]
    rows = list(map(json.loads, archive["turns.jsonl"].splitlines()))
    needed = needed_images(rows) - original_pictures(board, archive, rows).keys()
    identified = {}
    for file in original.rglob("*.jpg"):
        data = file.read_bytes()
        digest = sha256(data).hexdigest()
        if digest in needed:
            identified[digest] = data
    with tarfile.open(dest, "x:xz", preset=2) as output:
        for digest, data in sorted(identified.items()):
            entry = tarfile.TarInfo(digest + ".jpg")
            entry.size = len(data)
            output.addfile(entry, BytesIO(data))


def inputs_for(board, records, *, with_trial=True):
    ids = json.loads((HERE.parent / "identity.json").read_bytes())
    original = POINTS["load_archive"](HERE.parents[1] / f"{board}.tar.xz")
    assert json.loads(original["served.json"])["notebook"] == ids["parent"]
    old = list(map(json.loads, original["turns.jsonl"].splitlines()))
    new = []
    if with_trial:
        latest = POINTS["load_archive"](records / f"detour-{board}.tar.xz")
        assert json.loads(latest["served.json"])["notebook"] == ids["candidate"]
        new = list(map(json.loads, latest["turns.jsonl"].splitlines()))
    needed = needed_images(old)
    pictures = original_pictures(board, original, old)
    extra = POINTS["load_archive"](records / f"{board}-replay-images.tar.xz")
    for name, data in extra.items():
        digest = sha256(data).hexdigest()
        assert name == digest + ".jpg" and digest in needed and digest not in pictures
        pictures[digest] = data
    assert all(row["image_sha256"] in pictures for row in old if row["frame"] <= 240)
    return ids, original, old, new, pictures


def add_readings(old, new):
    additions = []
    for i, (prior, now) in enumerate(zip(old, new)):
        same_picture = (prior["frame"], prior["image_sha256"]) == (now["frame"], now["image_sha256"])
        if prior["frame"] != (i + 1) * 4 or not same_picture:
            break
        if i and not all(isinstance(row.get("previous"), dict) and POINTS["receipt"](row, earlier)
                         for row, earlier in ((prior, old[i - 1]), (now, new[i - 1]))):
            break
        if (prior.get("maze_scene") is None and (prior.get("maze_tiles") is None or prior.get("hud") is None)
                and now.get("maze_scene") is not None and prior["frame"] > 240):
            scene = now["maze_scene"]
            assert len(scene["cells"]) == 600 and isinstance(scene["hud"], dict)
            additions.append([prior["frame"], prior["image_sha256"], scene])
        if POINTS["choice"](prior) != POINTS["choice"](now):
            break
    return additions


def recover(board, book, kit, runtime, records):
    ids, original, _, _, pictures = inputs_for(board, records, with_trial=False)
    encoded = (records / f"{board}-patch.json.gz").read_bytes()
    payload = gzip.decompress(encoded)
    repaired = restore(original["turns.jsonl"], payload)
    with TemporaryDirectory() as directory:
        inputs = Path(directory)
        images = inputs / "pictures"
        images.mkdir()
        for digest, data in pictures.items():
            (images / (digest + ".jpg")).write_bytes(data)
        ledger = inputs / "turns.jsonl"
        ledger.write_bytes(original["turns.jsonl"])

        def replay():
            player = REPLAY["LOAD_PLAYER"](book, kit, runtime)
            return REPLAY["replay_decisions"](player, ids["candidate"], inputs, kit, 11996, measure_images=True)

        baseline = replay()
        ledger.write_bytes(b"".join(compact(row) + b"\n" for row in repaired))
        recovered = replay()
    return dict(previous_notebook=ids["parent"], replayed_notebook=ids["candidate"],
                original=baseline, recovered=recovered, readings_added=len(json.loads(payload)["frames"]),
                patch_bytes=len(encoded), patch_sha256=sha256(encoded).hexdigest())


def audit(board, records):
    ids, original, old, new, pictures = inputs_for(board, records)
    report = json.loads((records / f"{board}-replay.json").read_bytes())
    assert (report["previous_notebook"], report["replayed_notebook"]) == (ids["parent"], ids["candidate"])
    verify = run_path(str(HERE.parent / "replay_measurement.py"))["verify"]
    rows = {r["frame"]: r for r in old}
    assert list(rows) == list(range(4, 12000, 4))
    for name in ("original", "recovered"):
        if name == "recovered":
            additions = add_readings(old, new)
            encoded = (records / f"{board}-patch.json.gz").read_bytes()
            payload = gzip.decompress(encoded)
            assert payload == make_patch(original["turns.jsonl"], additions)
            assert len(additions) == report["readings_added"] and len(encoded) == report["patch_bytes"]
            assert sha256(encoded).hexdigest() == report["patch_sha256"]
            repaired = restore(original["turns.jsonl"], payload)
            rows = {r["frame"]: r for r in repaired}
            assert all(rows[f]["maze_scene"] == scene for f, _, scene in additions)
        measured = report[name]
        assert measured["notebook"] == ids["candidate"]
        eligible = {f for f, row in rows.items() if row.get("maze_scene") is not None}
        verify(rows, measured, eligible, pictures)
        stop = measured.get("frame", max(rows))
        jpeg_frames = [r for f, r in rows.items() if f <= stop and (f <= 240 or
                       (f not in eligible and (r["maze_tiles"] is None or r.get("hud") is None)
                        and r["image_sha256"] in pictures))]
        assert measured["jpeg_input_turns"] == len(jpeg_frames)
        assert measured["jpeg_input_bytes"] == sum(len(pictures[r["image_sha256"]]) for r in jpeg_frames)
    return dict(board=board, original_moves=report["original"]["matching_turns"],
                recovered_moves=report["recovered"]["matching_turns"], patch_bytes=report["patch_bytes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    pack = modes.add_parser("pictures")
    pack.add_argument("board", choices=CHECK["BOARDS"])
    pack.add_argument("original", type=Path)
    pack.add_argument("dest", type=Path)
    build = modes.add_parser("make")
    build.add_argument("board", choices=CHECK["BOARDS"])
    build.add_argument("--records", type=Path, default=HERE)
    run = modes.add_parser("replay")
    run.add_argument("board", choices=CHECK["BOARDS"])
    run.add_argument("book", type=Path)
    run.add_argument("kit", type=Path)
    run.add_argument("--records", type=Path, default=HERE)
    check = modes.add_parser("audit")
    check.add_argument("board", choices=CHECK["BOARDS"])
    check.add_argument("--records", type=Path, default=HERE)
    args = parser.parse_args()
    if args.mode == "pictures":
        pack_missing_images(args.board, args.original, args.dest)
    elif args.mode == "make":
        _, original, old, new, _ = inputs_for(args.board, args.records)
        encoded = make_patch(original["turns.jsonl"], add_readings(old, new))
        with gzip.GzipFile(filename="", mode="wb", fileobj=sys.stdout.buffer, mtime=0) as stream:
            stream.write(encoded)
    elif args.mode == "audit":
        print(json.dumps(audit(args.board, args.records), indent=2))
    else:
        ids = json.loads((HERE.parent / "identity.json").read_bytes())
        with TemporaryDirectory() as directory:
            runtime = Path(directory) / "notebook"
            REPLAY["build_runtime"](args.book, runtime, expected=ids)
            print(json.dumps(recover(args.board, args.book, args.kit, runtime, args.records), indent=2))
