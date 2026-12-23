"""Read the original cameras independently and prove each submitted black placement."""

from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
DIRECTIONS = [(x, y) for x in (-1, 0, 1) for y in (-1, 0, 1) if x or y]


def read(path):
    return json.loads(path.read_bytes())


def photographed_board(raw, rect):
    im = Image.open(BytesIO(raw)).convert("RGB")
    left, top, pitch = rect
    board = []
    for i in range(64):
        row, col = divmod(i, 8)
        x, y = round(left + (col + 0.5) * pitch), round(top + (row + 0.5) * pitch)
        if not (0 <= x < im.width and 0 <= y < im.height):
            board.append("?")
            continue
        offsets = ((0, 0), (3, 0), (-3, 0), (0, 3), (0, -3))
        colors = [
            im.getpixel((x + dx, y + dy))
            for dx, dy in offsets
            if 0 <= x + dx < im.width and 0 <= y + dy < im.height
        ]
        hi = median(max(p) for p in colors)
        lo = median(min(p) for p in colors)
        if hi < 96 and hi - lo < 43:
            board.append("B")
        elif lo > 160 and hi - lo < 54:
            board.append("W")
        elif sum(g - r > 45 and g - b > 45 for r, g, b in colors) > len(colors) // 2:
            board.append(".")
        else:
            board.append("?")
    return "".join(board)


def brackets(board, target, side="B"):
    if target is None or board[target] != ".":
        return []
    opposite = "W" if side == "B" else "B"
    row, col = divmod(target, 8)
    found = []
    for dx, dy in DIRECTIONS:
        x, y = col + dx, row + dy
        line = [target]
        while 0 <= x < 8 and 0 <= y < 8 and board[8 * y + x] == opposite:
            line.append(8 * y + x)
            x, y = x + dx, y + dy
        if len(line) > 1 and 0 <= x < 8 and 0 <= y < 8 and board[8 * y + x] == side:
            found.append(line + [8 * y + x])
    return found


def notation(index):
    return chr(ord("a") + index % 8) + str(1 + index // 8)


def reply_visible(before, pictures):
    # Black cannot create a white disc. Require a new white disc at a previously seen center.
    for frame, after in pictures:
        changed = [
            i
            for i, (old, new) in enumerate(zip(before, after, strict=True))
            if old in "B." and new == "W"
        ]
        if changed:
            return dict(frame=frame, cells=[notation(i) for i in changed])
    return None


def assess(folder, name, role, *, study=HERE):
    cfg = read(HERE / "courses.json")
    ids = read(study / "builds.json")
    practice = read(folder / "practice.json")
    (official,) = read(folder / "gga_run_details.json")["per_game_results"]
    packets = read(folder / "pictures.json")
    turns = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    assert (
        len(packets) == len(turns) == official["steps"]
        and practice["notebook_sha256"] == ids[role]["notebook"]
    )
    assert practice["source_sha256"] == ids[role]["agent"] and practice["seed"] == official["seed"]
    info = packets[0]["info"]
    assert not {"title", "genre", "game_id"}.intersection(info)
    assert [info["width"], info["height"]] == cfg[name]["size"]
    rect = read(HERE / "judge-grids.json")[name]

    @lru_cache(maxsize=256)
    def board(key):
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return photographed_board(raw, rect)

    frames = {}
    clicks = []
    for p, t in zip(packets, turns, strict=True):
        assert (p["frame"], p["image"]) == (t["frame"], t["image_sha256"])
        for seconds, key in p["recent"]:
            n = round(seconds * t["fps"])
            if n in frames:
                assert key == frames[n]
            frames[n] = key
        if t["tool"] == "click":
            x, y = t["params"]["x"], t["params"]["y"]
            row, col = int((y - rect[1]) // rect[2]), int((x - rect[0]) // rect[2])
            clicks.append(
                (p["frame"], p["image"], 8 * row + col if 0 <= row < 8 and 0 <= col < 8 else None)
            )
    order = sorted(frames)
    records = []
    reply = None
    for i, (n, key, target) in enumerate(clicks):
        before = board(key)
        lines = brackets(before, target)
        last = clicks[i + 1][0] if i + 1 < len(clicks) else order[-1]
        following = [(k, board(frames[k])) for k in order if n < k <= last]
        confirmed = next(
            (
                (k, row)
                for k, row in following
                if any(all(row[pos] == "B" for pos in line) for line in lines)
            ),
            None,
        )
        prev_reply = reply
        reply = reply_visible(before, following)
        if reply is None and confirmed is not None:
            reply = reply_visible(confirmed[1], [(k, b) for k, b in following if k > confirmed[0]])
        records.append(
            dict(
                frame=n,
                cell=notation(target) if target is not None else None,
                lines=[[notation(j) for j in line] for line in lines],
                image=key,
                confirmed_frame=confirmed[0] if confirmed else None,
                confirmed_image=frames[confirmed[0]] if confirmed else None,
                opponent_before=prev_reply,
            )
        )
    final = board(frames[order[-1]])
    counted = dict(black=final.count("B"), white=final.count("W"), unknown=final.count("?"))
    allowed = [notation(i) for i in range(64) if brackets(final, i)]
    terminal = "?" not in final and not any(
        brackets(final, i, side) for i in range(64) for side in "BW"
    )
    if terminal:
        reason = "finished"
    elif not clicks:
        reason = "no placements"
    elif not reply:
        reason = "opponent reply unconfirmed"
    elif not allowed:
        reason = "no visible bracket"
    else:
        reason = "bracket and opponent response still visible"
    return dict(
        course=name,
        role=role,
        notebook=practice["notebook_sha256"],
        seed=practice["seed"],
        seconds=official["elapsed_s"],
        turns=len(turns),
        expected_turns=299,
        frames=len(order),
        tools=dict(Counter(t["tool"] for t in turns)),
        dropped=official["dropped"],
        refused=official["cadence_stats"]["refused"],
        errors=official["action_errors"],
        relaunches=official["cadence_stats"]["relaunches"],
        first_image=frames[order[0]],
        last_image=frames[order[-1]],
        last_frame=order[-1],
        visible_final=counted,
        last_visible_brackets=allowed,
        last_reply=reply,
        end_evidence=reason,
        confirmed=sum(bool(c["lines"] and c["confirmed_frame"]) for c in records),
        proven_replies_before_next_click=sum(bool(c["opponent_before"]) for c in records[1:]),
        clicks=records,
    )


if __name__ == "__main__":
    folder, name, role, out = sys.argv[1:]
    row = assess(Path(folder), name, role)
    Path(out).write_text(json.dumps(row, indent=2) + "\n")
    print(
        {
            k: row[k]
            for k in ("course", "role", "turns", "confirmed", "visible_final", "end_evidence")
        }
    )
