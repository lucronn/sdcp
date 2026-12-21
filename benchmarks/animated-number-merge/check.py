"""Check acknowledged arrows against successive pictured boards in the gateway record."""

import argparse
import gzip
import itertools
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
KEYS = ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")


def slide(board, key):
    """Move and merge displayed numbers once per pair, in the order they meet."""
    result = [0] * 16
    gain = 0
    for lane in range(4):
        cells = [
            4 * lane + col if key in KEYS[:2] else 4 * col + lane for col in range(4)
        ]
        if key in ("ArrowRight", "ArrowDown"):
            cells.reverse()
        values = [board[i] for i in cells if board[i]]
        output = []
        i = 0
        while i < len(values):
            value = values[i]
            i += 1
            if i < len(values) and values[i] == value:
                value *= 2
                gain += value
                i += 1
            output.append(value)
        for cell, value in zip(cells, output):
            result[cell] = value
    return result, gain


def confirmed(receipt, tool, frame):
    return (
        receipt.get("ok") is True
        and receipt.get("tool") == tool
        and receipt.get("frame") == frame
        and not any(receipt.get(k) for k in ("replaced", "dropped", "error", "notice"))
    )


def classify_move(interval):
    before = interval[0]
    if before["board"] is None or len(interval) < 2:
        return "insufficient pictures", 0
    for left, right in itertools.pairwise(interval):
        if right["frame"] - left["frame"] != 4:
            return "gap in decisions", 0
        if not confirmed(right["previous"], left["tool"], right["frame"]):
            return "unconfirmed input", 0
    expected, gain = slide(before["board"], before["key"])
    if expected == before["board"]:
        return "arrow could not move the pictured board", 0
    after = interval[-1]["board"]
    if after is None:
        return "unreadable following board", 0
    changes = [(a, b) for a, b in zip(expected, after, strict=True) if a != b]
    if len(changes) == 1 and changes[0] in ((0, 2), (0, 4)):
        return "verified", gain
    if before["board"] == after:
        return "same pictured board", 0
    return "different transition", 0


def summarize(rows, seconds=360):
    frames = [r["frame"] for r in rows]
    assert frames == sorted(set(frames))
    assert all(
        r["fps"] == 20
        and r["grid_frames"] == 4
        and abs(r["seconds"] - r["frame"] / 20) < 1e-6
        for r in rows
    )
    actions = [i for i, row in enumerate(rows) if row["tool"] == "press_key"]
    assert all(
        row["tool"] == "skip" or row["tool"] == "press_key" and row["key"] in KEYS
        for row in rows
    )
    outcomes = Counter()
    verified_gain = 0
    for i, start in enumerate(actions):
        end = actions[i + 1] if i + 1 < len(actions) else len(rows) - 1
        kind, gain = classify_move(rows[start : end + 1])
        outcomes[kind] += 1
        verified_gain += gain
    first = {}
    for row in rows:
        if row["board"] is None:
            continue
        for value in row["board"]:
            if value:
                first.setdefault(value, row["frame"])
    scheduled = range(4, round(seconds * 20), 4)
    return {
        "decisions": len(rows),
        "expected_decisions": len(scheduled),
        "missing_frames": sorted(set(scheduled) - set(frames)),
        "arrows": len(actions),
        "waits": len(rows) - len(actions),
        "waits_on_unreadable_boards": sum(
            r["board"] is None and r["tool"] == "skip" for r in rows
        ),
        "unconfirmed_following_receipts": sum(
            not confirmed(b["previous"], a["tool"], b["frame"])
            for a, b in itertools.pairwise(rows)
        ),
        "agent_errors": sum(bool(r.get("agent_error")) for r in rows),
        "move_outcomes": dict(sorted(outcomes.items())),
        "verified_merge_points": verified_gain,
        "first_seen_tiles": dict(sorted(first.items())),
        "median_reply_ms": round(median(r["relay_ms"] for r in rows), 3),
        "first_picture": rows[0]["image_sha256"],
        "last_picture": rows[-1]["image_sha256"],
    }


def read_pictures(run, modules):
    """Use the pinned notebook's number reader on the original decision JPEGs."""
    sys.path.insert(0, str(modules))
    import agent

    journal = [
        json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()
    ]
    pictures = json.loads((run / "pictures.json").read_bytes())
    geometry = None
    known = {}
    for row, item in zip(journal, pictures, strict=True):
        key = row["image_sha256"]
        assert (row["frame"], key) == (item["frame"], item["image"])
        if key not in known:
            raw = (run / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key and row["image_bytes"] == len(raw)
            image = agent.game_thumbnail(raw, 512)
            ranks = agent.sliding_board(image, geometry) if geometry else None
            if ranks is None:
                geometry = agent.sliding_geometry(image)
                ranks = agent.sliding_board(image, geometry) if geometry else None
            known[key] = [2**rank if rank else 0 for rank in ranks] if ranks else None
        row["board"] = known[key]
    return journal


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--study",
        type=Path,
        default=HERE,
        help="Directory containing the published game record",
    )
    parser.add_argument(
        "--run",
        type=Path,
        help="Reread every decision JPEG in a local play.py output directory",
    )
    parser.add_argument(
        "--modules",
        type=Path,
        help="Installed notebook modules, if separate from the run",
    )
    parser.add_argument("--write-journal", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.run:
        records = read_pictures(
            args.run.resolve(), (args.modules or args.run / "notebook").resolve()
        )
    else:
        with gzip.open(args.study / "boards.jsonl.gz", "rb") as stream:
            records = [json.loads(line) for line in stream]
    if args.write_journal:
        raw = b"".join(
            json.dumps(r, separators=(",", ":")).encode() + b"\n" for r in records
        )
        args.write_journal.write_bytes(gzip.compress(raw, mtime=0))
    receipt = (args.run or args.study) / "practice.json"
    seconds = (
        60 * json.loads(receipt.read_bytes())["minutes"] if receipt.is_file() else 360
    )
    summary = summarize(records, seconds)
    encoded = json.dumps(summary, indent=2) + "\n"
    if args.check:
        assert json.loads(encoded) == json.loads(
            (args.study / "moves.json").read_bytes()
        )
        for name, photo in (("opening", records[0]), ("finish", records[-1])):
            assert (
                sha256((args.study / (name + ".jpg")).read_bytes()).hexdigest()
                == photo["image_sha256"]
            )
    print(encoded, end="")
