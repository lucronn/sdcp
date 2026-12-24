"""Reconstruct the two sides' legal drops from original camera pixels and input receipts."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageStat
import pyarrow.parquet as parquet

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def pictured(path, judge):
    with Image.open(path) as raw:
        image = raw.convert("RGB")
        if list(image.size) != judge["size"]:
            raise ValueError("Unexpected original camera size")
        board = []
        for y in judge["y"]:
            for x in judge["x"]:
                color = ImageStat.Stat(image.crop((x - 2, y - 2, x + 3, y + 3))).median
                nearby = [
                    label
                    for label, target in judge["colors"].items()
                    if max(abs(a - b) for a, b in zip(color, target))
                    <= judge["tolerance"]
                ]
                if len(nearby) != 1:
                    return None
                if nearby[0] != ".":
                    radius = round((judge["x"][1] - judge["x"][0]) * 0.22)
                    target = judge["colors"][nearby[0]]
                    for dx, dy in [
                        (radius, 0),
                        (-radius, 0),
                        (0, radius),
                        (0, -radius),
                    ]:
                        sample = image.getpixel((x + dx, y + dy))
                        if (
                            max(abs(a - b) for a, b in zip(sample, target))
                            > judge["tolerance"]
                        ):
                            return None
                board.append(nearby[0])
        return board


def line(board, who):
    for row in range(6):
        for col in range(7):
            for dr, dc in [(1, 0), (0, 1), (1, 1), (-1, 1)]:
                cells = [[row + i * dr, col + i * dc] for i in range(4)]
                if all(
                    0 <= y < 6 and 0 <= x < 7 and board[y * 7 + x] == who
                    for y, x in cells
                ):
                    return cells
    return None


def review(folder, course, *, judge=None):
    if judge is None:
        judge = read(HERE / "judge-cameras.json")[course]
    turns = [
        json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines()
    ]
    frames = read(folder / "pictures.json")
    receipt = read(folder / "practice.json")
    saved, = parquet.read_table(folder / "submission.parquet").to_pylist()
    if saved["game_id"] != receipt["game"] or saved["score"] != receipt["gateway_row"]["score"]:
        raise ValueError("Saved organizer row disagrees with the game receipt")
    (native,) = read(folder / "gga_run_details.json")["per_game_results"]
    assert frames and len(frames) == len(turns) == receipt["steps"] == native["steps"]
    assert not {"title", "game_id", "genre"}.intersection(frames[0]["info"])
    assert (
        read(folder / "notebook/listening.json")["notebook_sha256"]
        == receipt["notebook_sha256"]
    )
    timeline = {}
    for turn, frame in zip(turns, frames, strict=True):
        assert turn["fps"] == 20 and turn["grid_frames"] == 4
        assert (
            turn["frame"] == frame["frame"] and turn["image_sha256"] == frame["image"]
        )
        for when, key in frame["recent"] + [[frame["seconds"], frame["image"]]]:
            at = round(when * 20)
            assert timeline.setdefault(at, key) == key
    data = {}
    for key in set(timeline.values()):
        path = folder / "pictures" / (key + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == key
        data[key] = pictured(path, judge)
    clicks = []
    for index, turn in enumerate(turns):
        if turn["tool"] != "click":
            continue
        point = turn["params"]
        col = min(range(7), key=lambda x: abs(point["x"] - judge["x"][x]))
        matches = (
            abs(point["x"] - judge["x"][col]) < (judge["x"][1] - judge["x"][0]) / 2
        )
        ack = turns[index + 1]["previous"] if index + 1 < len(turns) else {}
        clicks.append(
            dict(
                frame=turn["frame"],
                column=col if matches else None,
                accepted=ack.get("ok") is True and ack.get("tool") == "click",
                used=False,
            )
        )
    board = ["."] * 42
    moves = []
    unresolved = []
    outcome = "unfinished"
    winning = None
    first_terminal = None
    unread = 0
    for at, key in sorted(timeline.items()):
        seen = data[key]
        if seen is None:
            unread += 1
            continue
        if first_terminal is not None or seen == board:
            continue
        if any(
            previous != "." and previous != current
            for previous, current in zip(board, seen)
        ):
            unresolved.append(dict(frame=at, reason="existing disc changed"))
            continue
        different = {i for i in range(42) if board[i] != seen[i]}
        if len(different) > 2:
            unresolved.append(dict(frame=at, reason="more than two additions"))
            continue
        while different:
            side = ("player", "computer")[len(moves) % 2]
            targets = [
                i
                for i in different
                if seen[i] == side and (i >= 35 or board[i + 7] != ".")
            ]
            if len(targets) != 1:
                unresolved.append(
                    dict(frame=at, reason="ambiguous turn or floating disc")
                )
                break
            (pos,) = targets
            drop = dict(side=side, column=pos % 7, row=pos // 7, frame=at, picture=key)
            if side == "player":
                last_player = next(
                    (m["frame"] for m in reversed(moves) if m["side"] == "player"), 0
                )
                options = [
                    c
                    for c in clicks
                    if not c["used"]
                    and c["column"] == pos % 7
                    and last_player <= c["frame"] < at
                    and c["accepted"]
                ]
                if len(options) == 1:
                    options[0]["used"] = True
                    drop["click_frame"] = options[0]["frame"]
            moves.append(drop)
            board[pos] = side
            different.remove(pos)
            winning = line(board, side)
            if winning is not None or "." not in board:
                outcome = side + " win" if winning else "tie"
                first_terminal = at
                break
    scheduled = list(range(4, 600, 4))
    return dict(
        notebook=receipt["notebook_sha256"],
        agent=receipt["source_sha256"],
        seed=native["seed"],
        drawn=native["picture_stats"]["drawn"],
        seconds=receipt["game_s"],
        replies=len(turns),
        missing_frames=sorted(set(scheduled) - {t["frame"] for t in turns}),
        errors={k: receipt[k] for k in ("agent_errors", "refused", "dropped")},
        organizer_errors=native["action_errors"],
        organizer_status=native["status"],
        raw_score=native["score"],
        saved_score=saved["score"],
        tools=dict(Counter(t["tool"] for t in turns)),
        unique_pictures=len(data),
        delivered_frames=len(timeline),
        unread_frames=unread,
        opening=timeline[min(timeline)],
        outcome=outcome,
        terminal_frame=first_terminal,
        winning_cells=winning,
        moves=moves,
        player_drops=sum(m["side"] == "player" for m in moves),
        opponent_drops=sum(m["side"] == "computer" for m in moves),
        confirmed_clicks=sum(c["used"] for c in clicks),
        clicks=clicks,
        unresolved=unresolved,
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("course", choices=("development", "transfer"))
    args = p.parse_args()
    print(json.dumps(review(args.folder, args.course), indent=2))
