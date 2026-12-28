"""Compare minefield click targets, pictured reveals and wins on the original 20 Hz clock."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache, partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


FREEZE = "ea9a1fe02e198ff301c6712045797899a21cd796d756a3db8b03cd14f09de996"
FIRST = "38d2f7beea96d01672e3b0d4741a8dcc5ae3332e80c91084633238a666c3f26f"
PARENT = "197b1914999e7a90d29b3bc59bdc038b62f7d917918ff3003c509b8301d1efcd"
CAMERA = "unfamiliar-paddle/camera_replay.py"
GRID = "pictured-minefield/responsive-grid"
READERS = {
    CAMERA: "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
    "board-starts/compare.py": "da5f974d59ef705d7c7512e44cf2d2e63d02cc355fc9b4c120be527006e03321",
    "board-starts/outcomes.py": "da02a5c6e8f32812d1730c8e852b470c5dc1e0dc4056b7c141f6389bd20e00d0",
    GRID + "/referee.py": "9bb55864bc90d38af56c8939f0211601a0ad89d93bb3f6bd535fb88db0144115",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def readers(benchmarks):
    from kaggle_evaluation.core.relay import Client

    for name, expected in READERS.items():
        require(digest(benchmarks / name) == expected, f"Reader changed: {name}")
    starts = run_path(str(benchmarks / "board-starts/compare.py"))
    camera = run_path(str(benchmarks / CAMERA))["camera_turns"]
    turns = partial(camera, serialize=partial(Client.serialize_request, None))
    grid = benchmarks / GRID
    ref = run_path(str(grid / "referee.py"))
    # Include the independent responsive-layout heading witnesses, in particular
    # the 459-pixel finish whose letter proportions differ from the wide board.
    folder = grid / "remaining-flags"
    labels = list(ref["heading_references"]())
    win, = starts["read"](folder / "combined-qualification/headings.json")
    mac_wins = starts["read"](folder / "pressed-flag/headings.json")
    for directory, witness, name in (
        (folder / "combined-qualification", win, "win"),
        *((folder / "pressed-flag", item, "win") for item in mac_wins),
        (folder / "calibration", starts["read"](folder / "calibration/witness.json"), "win"),
        (folder / "fresh", starts["read"](folder / "fresh/witness.json"), "loss"),
    ):
        data = (directory / witness["image"]).read_bytes()
        text = "YOU WIN!" if name == "win" else "BOOM! Game Over!"
        require(sha256(data).hexdigest() == witness["sha256"] and witness["transcription"] == text,
                "Heading reference changed")
        labels.append((name, ref["letters"](ref["rgb"](data), witness["board_top"])))
    return starts, turns, dict(ref, heading_references=lambda: labels)


def pictures(folder, rows, images, clicks, starts, ref):
    outcome = dict(passed=False, verified=0, actions=[], first_board=None)
    starts["outcomes"].minefield(ref, folder, rows, images, outcome)
    require(outcome["first_board"] and clicks and outcome["first_board"] <= clicks[0]["frame"],
            "No covered board before the first click")

    def pixels(key):
        return ref["rgb"]((folder / "pictures" / (key + ".jpg")).read_bytes())

    xs, ys = ref["opening_bounds"](pixels(outcome["opening"]))

    @cache
    def cells(key):
        return ref["tiles"](pixels(key), xs, ys)

    def count(tick):
        board = cells(images[tick])
        require("unknown" not in board and board.count("open") <= 80, f"Unreadable deadline at {tick}")
        return board.count("open")

    # Short recordings deliver through 19.80s. The long one includes 20.00s.
    # Stop before any automatic exposure of the whole board after a loss.
    deadline = min(400, outcome["scored_at"])
    outcome.update(revealed_20s=count(deadline), frame_20s=deadline)
    require(count(outcome["scored_at"]) == outcome["revealed"], "Final square count differs")
    terminal = outcome["terminal"]
    if terminal:
        tick = terminal["frame"]
        require(terminal["heading"] != "unrecognized" and tick < len(images), "Ambiguous ending")
        for frame in (tick + 1, len(images)):
            mark = ref["letters"](pixels(images[frame]), ys[0])
            require(ref["label"](mark, ref["heading_references"]()) == terminal["heading"],
                    "Unconfirmed terminal picture")
        if terminal["heading"] == "win":
            require(outcome["revealed"] == 80 and outcome["flags"] == 20, "Incomplete winning board")

    following = {a["frame"]: b["frame"] for a, b in zip(clicks, clicks[1:])}
    actions = outcome["actions"]
    outcome["twentieth"] = actions[19]["frame"] if len(actions) >= 20 else None
    for action in actions:
        request = action["request"]
        tick = request + 8
        action.update(next_request=following.get(request), matching_jpegs=None, single_open=None)
        if tick > len(images):
            continue
        streak = 1
        while streak < 4 and images[tick - streak] == images[tick]:
            streak += 1
        before, after = cells(images[request]), cells(images[tick])
        square = action["square"]
        changed = [i for i in range(100) if before[i] != after[i]]
        single = (changed == [square] and before[square] == "covered" and after[square] == "open")
        action.update(matching_jpegs=streak, single_open=single)
        if action["next_request"] == tick:
            require(single and streak >= 3 and rows[request // 4]["tool"] == "skip"
                    and all(images[f] == images[request] for f in range(request + 1, request + 5)),
                    f"Early click without an isolated stable reveal at {tick}")
    return outcome


def verify(folder, case, notebook, starts, turns, ref):
    game, official = starts["clock"](folder, case, notebook)
    steps = game["steps"]
    rows, images, clicks, keys = [], {}, [], []
    calls, wires = Counter(), sha256()
    for tick, (row, context, packet, _, _) in zip(range(4, 4 * steps + 1, 4), turns(folder, steps), strict=True):
        info = packet["info"]
        require([info["width"], info["height"]] == case["viewport"] and info["fps"] == 20
                and info["grid_frames"] == 4 and not {"title", "game_id", "genre"}.intersection(info)
                and all(info[k] == case[k] for k in ("controls", "description")), "Wrong game brief")
        require(packet["frame"] == tick and packet["elapsed_s"] == tick / 20
                and [t for t, _ in packet["frames"]] == [f / 20 for f in range(tick - 3, tick + 1)]
                and packet["frames"][-1][1] == packet["image"] and row["image_bytes"] == len(packet["image"])
                and 0 <= row["relay_ms"] < 200, f"Incomplete or late decision at {tick}")
        starts["receipt"](packet, rows[-1] if rows else None)
        if rows and rows[-1]["tool"] == "click":
            point = rows[-1]["params"]
            require(packet["held"]["pointer"] == [point["x"], point["y"]], "Click position disagrees")
        tool, params = row["tool"], row["params"]
        if tool == "press_key":
            require(case["key"] == row["key"] == "Enter" and params == {"key": "Enter"}, "Wrong start")
            keys.append(tick)
        elif tool == "click":
            require(params.get("button", "left") == "left" and set(params) <= {"x", "y", "button"}
                    and type(params["x"]) is type(params["y"]) is int
                    and 0 <= params["x"] < info["width"] and 0 <= params["y"] < info["height"]
                    and not packet["held"]["buttons"] and not packet["held"]["keys"], "Invalid click")
            clicks.append(row)
        else:
            require(tool == "skip" and not params, "Unexpected tool")
        for seconds, data in packet["frames"]:
            images[round(seconds * 20)] = sha256(data).hexdigest()
        wires.update(bytes.fromhex(context["wire_sha256"]))
        rows.append(row)
        calls[tool] += 1
    require(calls["skip"] == official["cadence_stats"]["skipped"] and not any(game["missed_reply_clocks"].values())
            and game["frame_hashes"] == dict(frames=steps, jpeg_bytes=sum(r["image_bytes"] for r in rows)),
            "Inconsistent request totals")
    outcome = pictures(folder, rows, images, clicks, starts, ref)
    start = applied = None
    if case["key"]:
        start, = keys
        applied = rows[start // 4]["previous"]["run_frame"]
        require(applied < outcome["first_board"] and images[1] != outcome["opening"]
                and all(images[f] == images[1] for f in range(1, applied + 1)), "Missing Enter title")
    else:
        require(not keys and outcome["first_board"] == 1, "Wrong direct opening")
    card = dict(notebook=notebook, agent=game["source_sha256"], seed=case["seed"], steps=steps,
                pictures=len(images), unique=len(set(images.values())), first=images[1], receipts=steps - 1,
                browser=official["render_stats"]["browser"], longest_ms=max(r["relay_ms"] for r in rows),
                calls=dict(calls), gateway=game["gateway_row"], ordered_requests=wires.hexdigest(),
                evidence={k: digest(folder / k) for k in starts["FILES"]}, start=start, applied=applied,
                first_move=clicks[0]["frame"], outcome=outcome)
    return card, [r["params"] for r in clicks]


def compare_pair(name, parent, trial):
    before, first = parent
    after, second = trial
    a, b = before["outcome"], after["outcome"]
    require(all(before[k] == after[k] for k in ("browser", "seed", "first", "steps", "start", "first_move"))
            and a["opening"] == b["opening"], f"Different openings on {name}")
    prefix = min(len(first), len(second))
    require(first[:prefix] == second[:prefix], f"Click paths diverge on {name}")
    for old, new in zip(a["actions"], b["actions"]):
        require(old["square"] == new["square"], f"Different safe click paths on {name}")
    old, new = a["twentieth"], b["twentieth"]
    gates = dict(twentieth=bool(old and new and 100 * new <= 85 * old),
                 safe=b["revealed"] >= a["revealed"] and b["revealed_20s"] >= a["revealed_20s"],
                 no_loss=all(not o["terminal"] or o["terminal"]["heading"] == "win" for o in (a, b)))
    if name == "long":
        gates["win"] = bool(a["terminal"] and b["terminal"] and gates["no_loss"]
                            and b["terminal"]["frame"] < a["terminal"]["frame"])
    return dict(parent=before, trial=after, prefix=prefix, gates=gates, passed=all(gates.values()),
                faster_percent=round(100 * (old - new) / old, 3) if old and new else None)


def compare(lab, benchmarks, kit):
    require(__debug__, "Public picture readers require assertions")
    freeze = lab / "freeze.json"
    frozen = digest(freeze)
    require(frozen in (FIRST, FREEZE), "Experiment differs from both frozen comparisons")
    plan = json.loads(freeze.read_bytes())
    require(plan["notebooks"]["parent"] == PARENT and set(plan["cases"]) == {"wide", "narrow", "long"},
            "Incorrect paired experiment")
    sys.path.insert(0, str(kit.resolve()))
    tools = readers(benchmarks)
    games = {}
    for name, case in plan["cases"].items():
        results = [verify(lab / "pairs" / f"{name}-{role}", case, plan["notebooks"][role], *tools)
                   for role in ("parent", "trial")]
        games[name] = compare_pair(name, *results)
        print(name, games[name]["faster_percent"], games[name]["gates"], flush=True)
    return dict(freeze_sha256=frozen, games=games, passed=all(g["passed"] for g in games.values()))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    report = compare(args.lab, args.benchmarks, args.kit)
    with args.output.open("x") as stream:
        print(json.dumps(report, indent=2, allow_nan=False), file=stream)
    sys.exit(0 if report["passed"] else 1)
