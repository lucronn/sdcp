"""Measure play after the title from original 20 Hz pictures and input receipts."""

import argparse
from bisect import bisect_right
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


ARROWS = {"ArrowLeft": (-1, 0), "ArrowRight": (1, 0),
          "ArrowUp": (0, -1), "ArrowDown": (0, 1)}


def recording(folder):
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    packets = json.loads((folder / "pictures.json").read_bytes())
    images = {}
    for row, packet in zip(rows, packets, strict=True):
        for seconds, key in packet["recent"]:
            frame = round(seconds * 20)
            if frame != len(images) + 1:
                raise ValueError("Discontinuous camera")
            images[frame] = key
        if (row["frame"] != packet["frame"] or row["frame"] != len(images)
                or packet["image"] != row["image_sha256"] or packet["image"] != images[len(images)]):
            raise ValueError("Decision and camera do not agree")
    for key in set(images.values()):
        if sha256((folder / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() != key:
            raise ValueError(f"Changed photograph {key}")
    return rows, images


def applied(rows, tool):
    for row, following in zip(rows, rows[1:]):
        if row["tool"] != tool:
            continue
        reply = following["previous"]
        if (reply.get("ok") is not True or reply.get("tool") != tool
                or any(reply.get(k) for k in ("error", "dropped", "replaced", "notice"))
                or not row["frame"] < reply["run_frame"] <= reply["received_frame"] <= following["frame"]):
            raise ValueError(f"Missing clean receipt for frame {row['frame']}")
        yield row, reply["run_frame"]


def event(images, row, ran, frame, kind, **details):
    return dict(request=row["frame"], applied=ran, frame=frame, seconds=frame / 20,
                before=row["image_sha256"], after=images[frame], confirmed=images[frame + 1],
                kind=kind, **details)


def warehouse(ref, folder, rows, images, result):
    result.update(win=None, crates=0, pushes=0)

    @cache
    def picture(key):
        try:
            return ref["photograph"](folder / "pictures" / (key + ".jpg"), key)
        except ValueError:
            return None

    start = next((t for t, key in images.items() if picture(key) and "player" in picture(key)), None)
    if start is None:
        return
    initial = picture(images[start])
    crates = len(initial["green"] + initial["gold"])
    result.update(first_board=start, opening=images[start], crates=crates)
    moves = ((r, ran) for r, ran in applied(rows, "press_key") if r["key"] in ARROWS)
    near = ref["near_point"]
    previous = initial
    for tick in range(start + 1, len(images) + 1):
        current = picture(images[tick])
        if not current:
            raise ValueError(f"Unreadable warehouse at frame {tick}")
        if previous.get("won"):
            if not current.get("won"):
                raise ValueError("Unstable win heading")
            continue
        if not current.get("won") and near(previous["player"], current["player"]):
            previous = current
            continue
        if tick == len(images):
            raise ValueError("Missing confirmation of last movement")
        # A prior move can appear after the following decision. Match changes
        # in order, using the same eight-frame window as the public checker.
        destination = previous["gold"][0] if current.get("won") else current["player"]
        dx, dy = (b - p for b, p in zip(destination, previous["player"]))
        for row, ran in moves:
            x, y = ARROWS[row["key"]]
            if ran <= tick <= ran + 8 and x * dx + y * dy > 10:
                break
        else:
            raise ValueError(f"Unmatched warehouse change at frame {tick}")
        if current.get("won"):
            # Check that the final key moves the last gold crate onto its pictured goal.
            before = picture(row["image_sha256"])
            box, = before["gold"]
            dx, dy = (b - p for b, p in zip(box, before["player"]))
            distance = dx * x + dy * y
            if (len(before["green"]) != crates - 1 or distance <= 20
                    or abs(dx - x * distance) > 4 or abs(dy - y * distance) > 4
                    or not any(near(g, (box[0] + dx, box[1] + dy)) for g in before["goals"])
                    or not picture(images[tick + 1]).get("won")):
                raise ValueError("Unconfirmed final push")
            action = event(images, row, ran, tick, "final_push", key=row["key"],
                           parked=crates, push_distance_px=distance)
            result["win"] = action
        else:
            if not near(current["player"], picture(images[tick + 1])["player"]):
                raise ValueError(f"Unconfirmed movement at frame {tick}")
            pushed = any(near(current["player"], p) for p in previous["gold"] + previous["green"])
            action = event(images, row, ran, tick, "push" if pushed else "walk",
                           key=row["key"], parked=len(current["green"]))
        result["actions"].append(action)
        previous = current

    # The public checker numbers its first board picture 1. Shift both clocks equally.
    offset = start - 1
    camera = {t - offset: key for t, key in images.items() if t >= start}
    turns = []
    for row in rows:
        if row["frame"] >= start:
            prior = row["previous"]
            turns.append(dict(row, frame=row["frame"] - offset,
                              previous=dict(prior, run_frame=prior.get("run_frame", 0) - offset)))
    win = result["win"]
    if win:
        win = dict(win, frame=win["frame"] - offset, request=win["request"] - offset)
    audit = ref["reconcile_keys"](turns, camera, picture, win)
    result.update(passed=bool(win), verified=audit["matched"], controls=audit,
                  pushes=sum(a["kind"] != "walk" for a in result["actions"]))


def minefield(ref, folder, rows, images, result):
    result.update(first_reveal=None, revealed=0, flags=0, terminal=None, scored_at=None)

    def pixels(key):
        return ref["rgb"]((folder / "pictures" / (key + ".jpg")).read_bytes())

    for key in dict.fromkeys(images.values()):
        try:
            xs, ys = ref["opening_bounds"](pixels(key))
        except ValueError:
            continue
        if ref["tiles"](pixels(key), xs, ys) == ("covered",) * 100:
            break
    else:
        return
    start = next(t for t in images if images[t] == key)
    result.update(first_board=start, opening=key)
    references = ref["heading_references"]()

    @cache
    def read(key):
        rgb = pixels(key)
        label = ref["label"](ref["letters"](rgb, ys[0]), references)
        return ref["tiles"](rgb, xs, ys), label

    board = {}
    for tick in range(start, len(images) + 1):
        cells, heading = read(images[tick])
        if heading:
            result["terminal"] = dict(frame=tick, heading=heading, picture=images[tick])
            # A loss exposes unplayed squares. Stop before that automatic reveal.
            if heading != "win":
                break
        if cells.count("open") > 80:
            raise ValueError(f"Too many open squares at frame {tick}")
        board[tick] = cells
        if heading:
            break
    last = max(board)
    result.update(scored_at=last, revealed=board[last].count("open"), flags=board[last].count("flag"))
    clicks = list(applied(rows, "click"))
    for i, (row, ran) in enumerate(clicks):
        params = row["params"]
        x, y = params["x"], params["y"]
        col, line = bisect_right(xs, x) - 1, bisect_right(ys, y) - 1
        if not (0 <= col < 10 and 0 <= line < 10 and params.get("button", "left") == "left"):
            continue
        square = line * 10 + col
        request = row["frame"]
        if request not in board or board[request][square] != "covered":
            continue
        stop = min(last, clicks[i + 1][0]["frame"]) if i + 1 < len(clicks) else last
        for tick in range(ran, stop):
            if board[tick][square] == board[tick + 1][square] == "open":
                result["actions"].append(event(images, row, ran, tick, "reveal", square=square,
                                               x=x, y=y, revealed=board[tick].count("open")))
                break
    if result["actions"]:
        result.update(passed=True, verified=len(result["actions"]), first_reveal=result["actions"][0])


def score(case, folder, benchmarks=None):
    if not __debug__:
        raise RuntimeError("Public referees require Python assertions")
    if benchmarks is None:
        root = Path(__file__).resolve().parents[1]
        benchmarks = root if root.name == "benchmarks" else root.parents[1] / "sdcp-progress/benchmarks"
    checker, source = {
        "walk": (warehouse, "crate-pushing/score.py"),
        "field": (minefield, "pictured-minefield/responsive-grid/referee.py"),
    }[case]
    rows, images = recording(Path(folder))
    result = dict(passed=False, first_board=None, opening=None, verified=0, actions=[])
    checker(run_path(str(Path(benchmarks) / source)), Path(folder), rows, images, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=("walk", "field"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--benchmarks", type=Path)
    args = parser.parse_args()
    print(json.dumps(score(args.case, args.folder, args.benchmarks), indent=2))
