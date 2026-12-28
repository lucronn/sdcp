"""Reconcile the numbered-slide recording with its 20 Hz camera and key receipts.

Run with Python -B and the original practice environment. Pass the numbers
directory containing inputs.json and game/, the pinned reader's module directory,
the public benchmarks directory and a fresh JSON output path.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


PINS = {
    "agent.py": "c61d1ad78f52f2a8c38bfecfcf26a5974e6307936c8df8572585d0d0a72e092a",
    "animated-number-merge/check.py": "31da6ef92d782106aa4c2db2f0d1422ad55a246d7f50459787c5b975663d9980",
    "unfamiliar-game-coverage/play_moves.py": "cf45a326481190c039a6cbe49eb9fd367cbd4c9a8e0fd6d158902b06bfb0cf2d",
    "unfamiliar-game-coverage/movement.json": "dd6a2763fda6e1c27027927e0efbb1e43d48e91f2996666b71636160898b8336",
}
KEYS = {"h": "ArrowLeft", "j": "ArrowDown", "k": "ArrowUp", "l": "ArrowRight"}
VECTORS = {"h": (-1, 0), "j": (0, 1), "k": (0, -1), "l": (1, 0)}


def camera(game, rows, confirmed):
    pictures = json.loads((game / "pictures.json").read_bytes())
    requests = map(json.loads, (game / "camera-requests.jsonl").read_bytes().splitlines())
    hashes, bad_receipts = {}, []
    for i, (row, item, request) in enumerate(zip(rows, pictures, requests, strict=True)):
        frame = row["frame"]
        fields = request["fields"]
        if not (
            frame == request["frame"] == item["frame"] == 4 * (i + 1)
            and fields["info"]["controls"] == pictures[0]["info"]["controls"]
            and fields["info"]["fps"] == 20 and fields["info"]["grid_frames"] == 4
            and fields["last_action"] == row["previous"]
            and len(item["recent"]) == 4 and item["image"] == item["recent"][-1][1]
        ):
            raise ValueError(f"Inconsistent camera journal at {frame}")
        for number, (time, digest) in enumerate(item["recent"], frame - 3):
            if abs(time * 20 - number) > 1e-6:
                raise ValueError(f"Camera time mismatch at {number}")
            hashes[number] = digest
        if not i:
            continue
        prior = rows[i - 1]
        keys = [prior["key"]] if prior["tool"] == "press_key" else []
        program = fields["program"]
        if not (
            confirmed(row["previous"], prior["tool"], frame)
            and item["held"]["keys"] == keys
            and (program[0]["keys"] if program else []) == keys
            and (not keys or prior["params"] == {"key": keys[0]}
                 and program[0]["start_frame"] == frame and program[0]["end_frame"] == frame + 2)
        ):
            bad_receipts.append(frame)
    for digest in set(hashes.values()):
        if len(digest) != 64 or not all(c in "0123456789abcdef" for c in digest):
            raise ValueError("Invalid JPEG name")
        if sha256((game / "pictures" / (digest + ".jpg")).read_bytes()).hexdigest() != digest:
            raise ValueError(f"JPEG mismatch for {digest}")
    return hashes, bad_receipts


def crossing(before, moving, geometry, board, key):
    """Look for a tile's face covering two points on its leading gutter."""
    x, y, pitch_x, pitch_y, size = geometry
    dx, dy = VECTORS[key]
    for cell, tile in enumerate(board):
        row, col = divmod(cell, 4)
        if not tile or not (0 <= col + dx < 4 and 0 <= row + dy < 4):
            continue
        for side in (-0.24 * size, 0.24 * size):
            a = x + col * pitch_x + dy * side
            b = y + row * pitch_y + dx * side
            face = before.getpixel((round(a + dx * size * .24), round(b + dy * size * .24)))
            edge = (round(a + dx * pitch_x / 2), round(b + dy * pitch_y / 2))
            old = max(abs(i - j) for i, j in zip(face, before.getpixel(edge)))
            new = max(abs(i - j) for i, j in zip(face, moving.getpixel(edge)))
            if old < 16 or new > 10:
                break
        else:
            return cell
    return None


def reconcile(game, rows, hashes, bad_receipts, referee):
    # read_pictures imported the original decoder, never the evaluated notebook.
    import agent

    def image(frame):
        raw = (game / "pictures" / (hashes[frame] + ".jpg")).read_bytes()
        return agent.game_thumbnail(raw, 512)

    geometry = agent.sliding_geometry(image(4))
    if not geometry:
        raise ValueError("No board in the opening picture")

    def board(frame):
        ranks = agent.sliding_board(image(frame), geometry)
        return [2 ** value if value else 0 for value in ranks] if ranks else None

    presses = [i for i, row in enumerate(rows) if row["tool"] == "press_key"]
    evidence = []
    for i, start in enumerate(presses):
        end = presses[i + 1] if i + 1 < len(presses) else len(rows) - 1
        row = rows[start]
        frame, key = row["frame"], row["key"]
        interval = rows[start:end + 1]
        old, gain = referee["classify_move"]([dict(row, key=KEYS[key]), *interval[1:]])
        attempt = {
            "frame": frame, "key": key, "decision_only": old, "decision_gain": gain,
            "outcome": "unknown", "gain": 0,
        }
        evidence.append(attempt)
        if start + 1 == len(rows):
            attempt["reason"] = "end before receipt"
            continue
        applied = rows[start + 1]["previous"].get("frame")
        attempt["applied"] = applied
        if any(frame < bad <= frame + 12 for bad in bad_receipts):
            attempt["reason"] = "unconfirmed receipt"
            continue
        if applied + 7 > len(hashes):
            attempt["reason"] = "end before settled picture"
            continue

        # At 20 Hz the pre-motion view repeats at applied+1 and +3.
        # Require a second read of the settled view at applied+7 as well.
        before, after = board(applied + 1), board(applied + 7)
        attempt.update(before_frame=applied + 1, before=before, after_frame=applied + 7, after=after)
        if before is None or after is None or before != board(applied + 3):
            attempt["reason"] = "unreadable or unstable board"
            continue
        expected, gain = referee["slide"](before, KEYS[key])
        adjacent = i + 1 < len(presses) and end == start + 1
        if adjacent:
            # The next key applies at +4. Its first pre-motion view (+5)
            # must already agree. Never infer this move from +7 alone.
            attempt["next_applied"] = rows[end + 1]["previous"]["frame"]
            if expected == before:
                if after == before and board(applied + 4) == before:
                    attempt.update(outcome="no_op", corroborated=applied + 4)
                else:
                    attempt["reason"] = "overlapping input"
                continue
            cell = crossing(image(applied + 1), image(applied + 2), geometry, before, key)
            if cell is None or board(applied + 5) != after:
                attempt["reason"] = "overlapping input"
                continue
            attempt.update(crossing_frame=applied + 2, crossing_cell=cell, corroborated=applied + 5)
        else:
            other = next((t for t in (applied + 6, applied + 8)
                          if t in hashes and board(t) == after), None)
            if other is None:
                attempt["reason"] = "unconfirmed settled board"
                continue
            attempt["corroborated"] = other
        changes = [(a, b) for a, b in zip(expected, after, strict=True) if a != b]
        if expected == before and after == before:
            attempt["outcome"] = "no_op"
        elif expected != before and changes in ([(0, 2)], [(0, 4)]):
            attempt.update(outcome="verified", gain=gain)
        else:
            attempt["reason"] = "unexplained transition"
    return evidence


def judge(folder, reader, benchmarks):
    for name, pin in PINS.items():
        path = (reader if name == "agent.py" else benchmarks) / name
        if sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError(f"Changed referee or decoder input {name}")
    public = benchmarks / "unfamiliar-game-coverage"
    original = json.loads((public / "movement.json").read_bytes())["numbers"]["candidate"]
    measure = run_path(str(public / "play_moves.py"))["measure"]
    record = measure(folder, benchmarks, reader)
    for field in ("kit_sha256", "date", "seed_salt", "seconds", "seed", "controls", "first_picture", "steps"):
        if record[field] != original[field]:
            raise ValueError(f"Unmatched exercise input {field}")
    # JSON object keys (including the tile values in first_seen_tiles) are strings.
    if record["notebook"] == original["notebook"] and json.loads(json.dumps(record)) != original:
        raise ValueError("Original evidence differs from the published measurement")
    game = folder / "game"
    referee = run_path(str(benchmarks / "animated-number-merge/check.py"))
    decoded = referee["read_pictures"](game, reader)
    hashes, bad = camera(game, decoded, referee["confirmed"])
    attempts = reconcile(game, decoded, hashes, bad, referee)
    counts = Counter(item["outcome"] for item in attempts)
    summary = {
        "camera_frames": len(hashes), "bad_receipt_frames": bad,
        "attempts": len(attempts), "verified": counts["verified"], "no_ops": counts["no_op"],
        "unknown": counts["unknown"], "merge_points": sum(item["gain"] for item in attempts),
        "verified_at_boundary": sum(a["outcome"] == "verified" and "crossing_frame" in a for a in attempts),
    }
    return {"summary": summary, "original_measure": record, "pins": PINS, "attempts": attempts}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Public referee requires assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("numbers", "reader", "benchmarks", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = judge(args.numbers.resolve(), args.reader.resolve(), args.benchmarks.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
    print(json.dumps(result["summary"]))
