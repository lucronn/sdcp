"""Compare the original January camera and move sequence through a specified control frame."""

from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from urllib.request import urlopen

import zstandard

from qualification import HERE, read
from verify_recording import CheckedDownload

ROLES = {"january-released": "control", "january-trial": "candidate"}


@contextmanager
def decompressed(source, expected_sha):
    if str(source).startswith("https://"):
        file = urlopen(source, timeout=120)
    else:
        file = Path(source).open("rb")
    with file:
        checked = CheckedDownload(file)
        with zstandard.ZstdDecompressor().stream_reader(
            checked, read_across_frames=True, closefd=False
        ) as stream:
            yield stream
            while stream.read(256 * 1024):
                pass
        if checked.hash.hexdigest() != expected_sha:
            raise ValueError("Unexpected original January archive")


def opening(source, expected_sha, endpoint, builds):
    records = {}
    participants = {}
    with (
        decompressed(source, expected_sha) as stream,
        tarfile.open(fileobj=stream, mode="r|") as tar,
    ):
        for item in tar:
            game, _, filename = item.name.partition("/")
            role = ROLES.get(game)
            if role is None or filename not in ("practice.json", "turns.jsonl"):
                continue
            if filename == "practice.json":
                if role in participants or not item.isfile():
                    raise ValueError(
                        f"Expected one original practice receipt for {role}"
                    )
                receipt = json.load(tar.extractfile(item))
                identity = builds["release" if role == "control" else "trial"]
                if (
                    receipt["game"],
                    receipt["notebook_sha256"],
                    receipt["source_sha256"],
                ) != ("blarglike", identity["notebook"], identity["agent"]):
                    raise ValueError("The recording belongs to a different player")
                participants[role] = receipt["notebook_sha256"]
                continue
            if role in records or not item.isfile():
                raise ValueError(f"Expected one original journal for {role}")
            rows = []
            for line in tar.extractfile(item):
                row = json.loads(line)
                if rows and row["frame"] <= rows[-1]["frame"]:
                    raise ValueError("Unordered camera clock")
                rows.append(row)
                if row["frame"] > endpoint:
                    break
            if not rows or rows[-1]["frame"] <= endpoint:
                raise ValueError("Missing decision after the requested frame")
            records[role] = rows
    if set(records) != set(ROLES.values()) or participants.keys() != records.keys():
        raise ValueError("Missing January arm")
    return records


def compare(current, previous, frame=168, *, repeat=None):
    if frame <= 0 or frame % 4:
        raise ValueError("Use a scheduled maze decision frame")
    digests = {
        "current": read(HERE / "native/first/january/archive.json")["sha256"],
        "previous": read(HERE.parent / "january-repeats.json")["camera_archives"][0],
    }
    inputs = {}
    entries = {}
    sources = [("current", current, HERE), ("previous", previous, HERE.parent)]
    if repeat is not None:
        digests["repeat"] = read(HERE / "native/repeat/january/archive.json")["sha256"]
        sources.append(("repeat", repeat, HERE))
    for attempt, source, study in sources:
        builds = read(study / "builds.json")
        for role, turns in opening(source, digests[attempt], frame, builds).items():
            name = (
                "current"
                if (attempt, role) == ("current", "control")
                else attempt + "_" + role
            )
            prefix = turns[:-1]
            inputs[name] = [
                (t["frame"], t["image_sha256"], t["tool"], t["params"]) for t in prefix
            ]
            if attempt != "repeat" and [t["frame"] for t in prefix] != list(
                range(4, frame + 1, 4)
            ):
                raise ValueError("Missing a scheduled move within the compared history")
            target = next((t for t in prefix if t["frame"] == frame), None)
            following = turns[-1]["frame"]
            entries[name] = dict(
                notebook=builds["release" if role == "control" else "trial"][
                    "notebook"
                ],
                round_trip_ms=target["relay_ms"] if target else None,
                next_frame=following,
                missing_before_next=(following - frame) // 4 - 1 if target else None,
            )
    shared = inputs["current"]
    for name, seq in inputs.items():
        matched = seq == shared
        if not matched and not name.startswith("repeat_"):
            raise ValueError("The four original histories differ")
        entries[name]["history_matches"] = matched
        entries[name]["delivered_through_target"] = len(seq)
    return dict(
        game_seconds=frame / 20,
        frame=frame,
        identical_pictures_and_moves=len(shared),
        picture=shared[-1][1],
        tool=shared[-1][2],
        sequence_sha256=sha256(
            json.dumps(shared, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest(),
        originals=digests,
        participants=entries,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "current", help="Local file or HTTPS URL for first-january.tar.zst"
    )
    parser.add_argument(
        "previous",
        help="Local file or HTTPS URL for mac-local-january-flower-pair.tar.zst",
    )
    parser.add_argument("--write", action="store_true")
    parser.add_argument(
        "--repeat", help="Local file or HTTPS URL for repeat-january.tar.zst"
    )
    args = parser.parse_args()
    result = compare(args.current, args.previous, repeat=args.repeat)
    path = HERE / "matched-opening.json"
    if args.write:
        path.write_text(json.dumps(result, indent=2) + "\n")
    elif read(path) != result:
        raise ValueError("Archive comparison differs from the published timing")
    print(json.dumps(result["participants"], indent=2))
