"""Compare both complete candidate traces and the opening round trips on the dedicated Mac."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from audit_archive import copy_receipts
from pack_pair import digest

GAMES = ("january-released", "january-trial")


def read_trace(archive, expected):
    if digest(archive) != expected:
        raise ValueError(f"Different camera archive: {archive.name}")
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        copy_receipts(archive, directory, GAMES)
        result = {}
        for game in GAMES:
            with (directory / game / "turns.jsonl").open() as stream:
                rows = list(map(json.loads, stream))
            frames = [row["frame"] for row in rows]
            if frames != sorted(set(frames)):
                raise ValueError("The camera has duplicate or out-of-order turns")
            result[game] = {row["frame"]: row for row in rows}
        return result


def compare(first, repeat):
    receipts = [json.loads(path.read_bytes()) for path in (HERE / "january-first-attempt/archive.json", HERE / "january-archive.json")]
    before, after = [read_trace(path, info["sha256"]) for path, info in zip((first, repeat), receipts)]
    a, b = before[GAMES[1]], after[GAMES[1]]
    frames = list(range(4, 12000, 4))
    if sorted(a) != frames or sorted(b) != frames:
        raise ValueError("Both candidate cameras need all 2,999 scheduled turns")

    def move(row):
        return row["tool"], row["params"]

    matched_moves = sum(move(a[f]) == move(b[f]) for f in frames)
    matched_pictures = sum(a[f]["image_sha256"] == b[f]["image_sha256"] for f in frames)
    both = sum(move(a[f]) == move(b[f]) and a[f]["image_sha256"] == b[f]["image_sha256"] for f in frames)
    opening = [{"game_seconds": f / 20, "frame": f,
                "control_round_trip_ms": after[GAMES[0]].get(f, {}).get("relay_ms"),
                "candidate_round_trip_ms": b[f]["relay_ms"]} for f in frames[:10]]
    return {"camera_archives": [r["sha256"] for r in receipts], "candidate_decisions_per_run": len(frames),
            "matching_candidate_moves": matched_moves, "matching_candidate_pictures": matched_pictures,
            "matching_candidate_picture_and_move": both, "dedicated_opening": opening}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("first", type=Path)
    cli.add_argument("repeat", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    record = compare(args.first, args.repeat)
    if args.check:
        if record != json.loads((HERE / "january-repeats.json").read_bytes()):
            raise ValueError("The archived turns differ from the published counts")
    else:
        print(json.dumps(record, indent=2))
