"""Check the organizer clock, delivered title click and pictured outcomes of all eight runs."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

from PIL import Image


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_title(folder, case, first):
    x, y = case["center"]
    with Image.open(folder / "pictures" / (first + ".jpg")) as image:
        require(list(image.size) == case["viewport"], "Wrong title viewport")
        # Check the button's contrasting face and centered white lettering in the camera.
        green = image.getchannel("G")
        face = green.point(lambda value: 255 if value > 95 else 0).getbbox()
        expected = (x - 120, y - 40, x + 120, y + 40)
        require(face and all(abs(a - b) <= 3 for a, b in zip(face, expected)), "Missing button")
        ink = image.convert("L").point(lambda value: 255 if value > 195 else 0)
        bounds = ink.getbbox()
        require(bounds, "Empty button")
        left, top, right, bottom = bounds
        require(abs(left + right - 2 * x) <= 8 and abs(top + bottom - 2 * y) <= 16
                and 65 <= right - left <= 105 and 25 <= bottom - top <= 43, "Missing label")
        # At this font and size the descender in Play makes it taller and narrower than Start.
        aspect = (right - left) / (bottom - top)
        low, high = {"Play": (1.9, 2.5), "Start": (2.5, 3.2)}[case["label"]]
        require(low < aspect < high, "Unexpected label silhouette")


def check_help(folder, benchmarks, moves, reveals):
    """Account for help clicks separately. They mark mines without opening safe cells."""
    import outcomes

    known = {event["request"] for event in reveals}
    if len(moves) == len(known):
        return []
    source = benchmarks / "pictured-minefield/visible-help/score.py"
    require(sha256(source.read_bytes()).hexdigest() ==
            "f040f32ac2f9c516f0ee49dd5901b4b57494551b5cb5f4c1660cd5b75acb2954",
            "Different help referee")
    reader = run_path(str(source))["Observer"](source.parent)
    rows, images = outcomes.recording(folder)
    ticks = {row["frame"]: tick for row, tick in outcomes.applied(rows, "click")}

    def view(frame):
        return reader.read((folder / "pictures" / (images[frame] + ".jpg")).read_bytes())

    hints = []
    for index, move in enumerate(moves):
        request = move["frame"]
        if request in known:
            continue
        point = move["params"]
        require(600 <= point["x"] < 700 and 630 <= point["y"] < 670, "Unverified board click")
        before = view(request)
        require(before and before.remaining > 0, "No visible hint left")
        stop = moves[index + 1]["frame"] if index + 1 < len(moves) else max(images)
        for tick in range(ticks[request], stop):
            after = view(tick)
            if (after and after.board == before.board and before.flags < after.flags
                    and len(after.flags - before.flags) == 1 and after.remaining == before.remaining - 1
                    and after.flags_left == before.flags_left - 1 and view(tick + 1) == after):
                flag, = after.flags - before.flags
                hints.append(outcomes.event(images, move, ticks[request], tick, "help",
                                            flag=flag, remaining=after.remaining, flags_left=after.flags_left))
                break
        else:
            raise ValueError(f"Missing pictured help response after frame {request}")
    return hints


def score(name, folder, benchmarks, start, moves):
    import discs
    import outcomes

    if name in ("walk", "field"):
        result = outcomes.score(name, folder, benchmarks)
        if name == "walk":
            passed = result["win"] and result["win"]["parked"] == result["crates"] == 7
        else:
            result["hints"] = check_help(folder, benchmarks, moves, result["actions"])
            passed = result["revealed"] >= 60 and result["verified"] + len(result["hints"]) == len(moves)
        require(result["passed"] and passed, "Insufficient play in " + name)
        return result

    images, clicks = discs.recording(folder)
    require(clicks.popleft()["request"] == start, "Missing title click")
    evaluate = discs.columns if name == "columns" else discs.captures
    result = evaluate(folder, benchmarks, images, clicks)
    count = sum("request" in event for event in result["history"])
    win = result["outcome"] == "player win"
    require(not clicks and count == len(moves), "Click without a confirmed board move")
    require(count >= 4 if name == "columns" else win, "Insufficient play in " + name)
    first = result["first"]
    return dict(result, case=name, player_moves=count, verified=count, passed=True,
                first_board=first["frame"], opening=first["image"], win=win)


def verify(folder, case, name, role, notebook, benchmarks, turns):
    import compare as boards

    game, official = boards.clock(folder, case, notebook)
    steps = game["steps"]
    rows, hashes = [], []
    pointer = None
    for frame, (row, _, packet, _, _) in zip(range(4, steps * 4 + 1, 4), turns(folder, steps), strict=True):
        info = packet["info"]
        require([info["width"], info["height"]] == case["viewport"] and info["fps"] == 20
                and info["grid_frames"] == 4 and all(info[k] == case[k] for k in ("controls", "description"))
                and not {"title", "game_id", "genre"}.intersection(info), "Unexpected player information")
        require(frame == packet["frame"] and packet["elapsed_s"] == frame / 20
                and [t for t, _ in packet["frames"]] == [i / 20 for i in range(frame - 3, frame + 1)]
                and packet["frames"][-1][1] == packet["image"]
                and row["image_bytes"] == len(packet["image"]), f"Missing image at {frame}")
        previous = rows[-1] if rows else None
        boards.receipt(packet, previous)
        require(packet["held"]["pointer"] == pointer, f"Wrong pointer at {frame}")
        if not previous:
            require(not any(packet["held"].values()) and not packet["program"], "Input before the start")
        tool, params = row["tool"], row["params"]
        if tool == "press_key":
            require(name == "walk" and params == {"key": row["key"]}
                    and row["key"] in ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"), "Wrong key")
        elif tool == "click":
            require(params.keys() <= {"x", "y", "button"} and params.get("button", "left") == "left"
                    and type(params["x"]) is type(params["y"]) is int
                    and 0 <= params["x"] < info["width"] and 0 <= params["y"] < info["height"], "Wrong click")
            pointer = [params["x"], params["y"]]
        else:
            require(tool == "skip" and params == {}, "Invalid reply")
        hashes.extend(sha256(raw).hexdigest() for _, raw in packet["frames"])
        rows.append(row)
    calls = Counter(r["tool"] for r in rows)
    byte_count = sum(r["image_bytes"] for r in rows)
    require(calls["skip"] == official["cadence_stats"]["skipped"] and rows[-1]["tool"] == "skip"
            and game["frame_hashes"] == dict(frames=steps, jpeg_bytes=byte_count), "Inconsistent totals")
    card = dict(notebook=notebook, agent=game["source_sha256"], seed=case["seed"], steps=steps,
                pictures=len(hashes), unique=len(set(hashes)), first=hashes[0], receipts=steps - 1,
                browser=official["render_stats"]["browser"], longest_ms=max(r["relay_ms"] for r in rows),
                input_timeouts=official["render_stats"]["input_timeouts"], calls=dict(calls),
                gateway=game["gateway_row"], evidence={k: boards.digest(folder / k) for k in boards.FILES})
    check_title(folder, case, hashes[0])
    if role == "parent":
        require(card["unique"] == 1 and calls["skip"] == steps, "Parent played through the title")
        return card
    actions = [row for row in rows if row["tool"] != "skip"]
    require(len(actions) >= 2 and actions[0]["tool"] == "click", "Missing title click or gameplay")
    opening, *moves = actions
    start, point = opening["frame"], opening["params"]
    x, y = case["center"]
    require(x - 120 <= point["x"] < x + 120 and y - 40 <= point["y"] < y + 40, "Missed title")
    applied = rows[start // 4]["previous"]["run_frame"]
    require(len(set(hashes[:applied])) == 1 and (name != "walk" or calls["click"] == 1),
            "Unstable title or extra click")
    result = score(name, folder, benchmarks, start, moves)
    first_move = moves[0]["frame"]
    require(applied < result["first_board"] <= first_move and result["opening"] != hashes[0]
            and hashes[0] not in hashes[result["first_board"] - 1:], "Input before board or title returned")
    return dict(card, start=start, applied=applied, point=point, first_move=first_move, outcome=result)


def compare(lab, benchmarks):
    setup = run_path(str(Path(__file__).with_name("replay.py")))
    plan = setup["frozen"](lab, benchmarks)
    import compare as boards
    from kaggle_evaluation.core.relay import Client

    require(boards.digest(benchmarks / boards.CAMERA) == boards.READERS[boards.CAMERA], "Different camera")
    camera = run_path(str(benchmarks / boards.CAMERA))["camera_turns"]
    turns = partial(camera, serialize=partial(Client.serialize_request, None))
    games = {}
    for name, case in plan["cases"].items():
        pair = {}
        for role, notebook in plan["notebooks"].items():
            folder = lab / "pairs" / (name + "-" + role)
            pair[role] = verify(folder, case, name, role, notebook, benchmarks, turns)
        require(all(pair["parent"][k] == pair["trial"][k] for k in ("browser", "seed", "first", "steps")),
                "Different openings")
        games[name] = pair
        print(name, pair["trial"]["outcome"]["verified"], "verified", flush=True)
    totals = {key: sum(record[key] for pair in games.values() for record in pair.values())
              for key in ("steps", "pictures", "receipts", "input_timeouts")}
    require(tuple(totals.values()) == (992, 3968, 984, 0), "Incomplete comparison")
    return dict(freeze_sha256=setup["FREEZE"], games=games, totals=totals, passed=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Use the public referees with assertions enabled")
    sys.path.insert(0, str(args.kit.resolve()))
    result = compare(args.lab.resolve(), args.benchmarks.resolve())
    from play import save
    save(args.output, result)
