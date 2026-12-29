"""Check organizer receipts against visible selections, matches, refills and score changes."""
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from hashlib import sha256
from io import BytesIO
from itertools import groupby
from math import dist
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32

from PIL import Image


def require(value, reason):
    if not value:
        raise ValueError(reason)


def counter(image, y):
    patterns = ["abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg"]
    probes = [(11, 2), (20, 10), (20, 28), (11, 36), (2, 28), (2, 10), (11, 19)]
    value = 0
    for x in (545, 575):
        lit = "".join(name for name, (dx, dy) in zip("abcdefg", probes)
                      if min(image.getpixel((x + dx, y + dy))) > 165)
        value = 10 * value + patterns.index(lit)
    return value


def centers(grid):
    return [(grid["left"] + col * grid["pitch"] + grid["pitch"] // 2,
             grid["top"] + row * grid["pitch"] + grid["pitch"] // 2)
            for row in range(grid["rows"]) for col in range(grid["cols"])]


def photograph(jpeg, grid):
    palette = [(255, 82, 94), (55, 204, 133), (69, 157, 250), (255, 206, 61),
               (188, 112, 255), (255, 131, 47)]
    tiles, selected = [], []
    with Image.open(BytesIO(jpeg)) as image:
        require(image.size == (640, 400), "Unexpected viewport")
        for i, (x, y) in enumerate(centers(grid)):
            rgb = image.getpixel((x, y))
            choices = [j for j, color in enumerate(palette) if dist(rgb, color) < 32]
            if min(rgb) > 215:
                tiles.append(None)  # The brief clearing animation covers matched pieces.
            else:
                require(len(choices) == 1, f"Unclear tile at {(x, y)}: {rgb}")
                tiles.append(choices[0])
            border = y - grid["pitch"] // 2 + 2
            if min(image.getpixel((x, border))) > 165:
                selected.append(i)
        require(len(selected) <= 1, "Multiple selections")
        return dict(tiles=tiles, selected=selected[0] if selected else None,
                    score=(counter(image, 134), counter(image, 236)))


def matches(tiles, cols):
    rows = [range(i, i + cols) for i in range(0, len(tiles), cols)]
    columns = [range(i, len(tiles), cols) for i in range(cols)]
    marked = set()
    for axis in rows + columns:
        for _, group in groupby(axis, key=tiles.__getitem__):
            line = list(group)
            if len(line) >= 3:
                marked.update(line)
    return marked


def best_clear(tiles, cols):
    """Independently enumerate exchanges in a settled camera picture."""
    require(None not in tiles and not matches(tiles, cols), "Incomplete board or existing line")
    best = 0
    for a in range(len(tiles)):
        for b in (a + 1, a + cols):
            if b >= len(tiles) or (b == a + 1 and b % cols == 0):
                continue
            swapped = tiles.copy()
            swapped[a], swapped[b] = tiles[b], tiles[a]
            best = max(best, len(matches(swapped, cols)))
    require(best > 0, "Dead board")
    return best


def delivery(packet, previous, program, pointer):
    """Expand a requested gesture independently and compare each delivered program suffix."""
    from gga.inputs import Inputs, schedule

    ack, tick = packet["last_action"], packet["frame"]
    if previous is None:
        require(not ack, "Receipt before the first command")
    else:
        ran, got = ack["run_frame"], ack["received_frame"]
        require(ack["tool"] == previous["tool"] and ack["ok"] is True and type(ran) is type(got) is int
                and tick - 4 < ran <= got <= ack["frame"] == tick
                and not any(ack.get(k) for k in ("error", "dropped", "refused", "notice", "replaced")),
                f"Missing or failed receipt at {tick}")
        if previous["tool"] != "skip":
            steps = Inputs(None).steps(previous["tool"], previous["params"])
            starts, end, _ = schedule(steps, tick, set(), set())
            stops = starts[1:] + [end + packet["info"]["watchdog_frames"]]
            program = [dict(keys=[], buttons=step["buttons"], x=step.get("x"), y=step.get("y"),
                            start_frame=start, end_frame=stop)
                       for step, start, stop in zip(steps, starts, stops, strict=True)]
            previous["delivery"] = dict(run_frame=ran, received_frame=got, applied=tick,
                                        release=starts[-1], program=program)
    for step in program:
        if step["start_frame"] <= tick and step["x"] is not None:
            pointer = [step["x"], step["y"]]
    remaining = [p for p in program if p["end_frame"] > tick]
    buttons = remaining[0]["buttons"] if remaining else []
    duration = (remaining[-1]["start_frame"] - tick) / 20 if buttons else 0
    require(packet["program"] == remaining and packet["program_left_s"] == duration
            and packet["held"] == dict(keys=[], buttons=buttons, pointer=pointer),
            f"Different pointer or input program at {tick}")
    return remaining, pointer


def cell(point, grid):
    candidates = [i for i, center in enumerate(centers(grid)) if dist(point, center) <= 3]
    require(len(candidates) == 1, f"Input off center at {point}")
    return candidates[0]


def audit_swap(first, last, frames, grid):
    click = first["tool"] == "click"
    point = [first["params"]["x"], first["params"]["y"]]
    suffix = "" if click else "2"
    target = [last["params"]["x" + suffix], last["params"]["y" + suffix]]
    a, b = cell(point, grid), cell(target, grid)
    request, start = first["frame"], first["delivery"]["applied"]
    before = frames[request]
    tiles = before["tiles"].copy()
    require(before["selected"] is None and tiles == frames[request - 1]["tiles"], "Unsettled board")
    end = last["delivery"]
    applied = end["applied"] if click else end["release"]
    selected = next(t for t in (start, start + 1) if frames[t]["selected"] == a)
    require(not click or selected <= last["frame"], "Second click before selection")
    lit = next(t for t in (applied, applied + 1) if frames[t]["score"] != before["score"])
    require(all(frames[t]["tiles"] == tiles and frames[t]["score"] == before["score"]
                and frames[t]["selected"] == (a if t >= selected else None)
                for t in range(request, lit)), "Unconfirmed selection or changed target")

    adjacent = dist(centers(grid)[a], centers(grid)[b]) == grid["pitch"]
    tiles[a], tiles[b] = tiles[b], tiles[a]
    cleared = matches(tiles, grid["cols"]) if adjacent else set()
    swaps, errors = before["score"]
    expected = (swaps + 1, errors) if cleared else (swaps, errors + 1)
    settled = next(t for t in range(lit, lit + 6) if None not in frames[t]["tiles"])
    after = frames[settled]["tiles"]
    require(frames[settled + 1]["tiles"] == after
            and all(frames[t]["score"] == expected and frames[t]["selected"] is None
                    for t in range(lit, settled + 2)), "Counter or settled board mismatch")
    if cleared:
        flash = [None if i in cleared else c for i, c in enumerate(tiles)]
        changed = {i for i, (x, y) in enumerate(zip(tiles, after)) if x != y}
        require(settled > lit and all(frames[t]["tiles"] == flash for t in range(lit, settled))
                and changed == cleared and after != before["tiles"], "Missing match or incorrect refill")
    else:
        require(after == before["tiles"], "Board changed after an invalid move")
    return dict(request=request, second_request=last["frame"] if click else None, point=point, target=target,
                selected=selected, applied=end["applied"], release=end["release"], first_lit=lit,
                path=[] if click else end["program"], settled=settled, verified=bool(cleared),
                cleared=len(cleared), before=before["picture"], picture=frames[lit]["picture"],
                after=frames[settled]["picture"])


def results(rows, frames, grid):
    gestures = [r for r in rows if r["tool"] != "skip"]
    width = 2 if gestures and gestures[0]["tool"] == "click" else 1
    require(len(gestures) % width == 0 and frames[1]["score"] == (0, 0), "Incomplete game or selection")
    swaps = []
    previous = 1
    best = best_clear(frames[previous]["tiles"], grid["cols"])
    for i in range(0, len(gestures), width):
        first, last = gestures[i], gestures[i + width - 1]
        require(first["frame"] > previous and all(frames[t] == frames[previous]
                for t in range(previous, first["frame"] + 1)), "Unexplained picture change")
        move = audit_swap(first, last, frames, grid)
        move["best_clear"] = best
        swaps.append(move)
        previous = move["settled"]
        best = best_clear(frames[previous]["tiles"], grid["cols"])
    score, errors = frames[len(frames)]["score"]
    require(all(frames[t] == frames[previous] for t in range(previous, len(frames) + 1))
            and score == sum(m["verified"] for m in swaps) and errors == len(swaps) - score,
            "Unexplained final score")
    return dict(verified=score, invalid=errors, cleared=sum(m["cleared"] for m in swaps),
                optimal=sum(m["cleared"] == m["best_clear"] for m in swaps), swaps=swaps)


def verify(folder, case, notebook, boards, camera):
    from gga.protocol import validate

    game, official = boards.clock(folder, case, notebook)
    rows, frames, readings = [], {}, {}
    pointer, program = None, []
    gesture = case["controls"].split()[0].lower()
    steps = game["steps"]
    for tick, (row, _, packet, _, _) in zip(range(4, steps * 4 + 1, 4), camera(folder, steps), strict=True):
        info = packet["info"]
        require([info["width"], info["height"]] == case["viewport"] and info["fps"] == 20
                and info["grid_frames"] == 4 and all(info[k] == case[k] for k in ("controls", "description"))
                and not {"game_id", "title", "genre"}.intersection(info), "Unexpected game brief")
        require(tick == packet["frame"] and packet["elapsed_s"] == tick / 20
                and info["remaining_s"] == round(case["seconds"] - tick / 20, 1)
                and [t for t, _ in packet["frames"]] == [i / 20 for i in range(tick - 3, tick + 1)]
                and packet["frames"][-1][1] == packet["image"] and len(packet["image"]) == row["image_bytes"],
                f"Incomplete camera packet at {tick}")
        program, pointer = delivery(packet, rows[-1] if rows else None, program, pointer)
        action, params = row["tool"], row["params"]
        require(validate(action, params, *case["viewport"]) == params, "Invalid SDK command")
        if action != "skip":
            require(action == gesture and params.get("button", "left") == "left" and tick < steps * 4
                    and not packet["held"]["buttons"] and not packet["program_left_s"], "Invalid gesture")
        for seconds, jpeg in packet["frames"]:
            key = sha256(jpeg).hexdigest()
            if key not in readings:
                readings[key] = dict(photograph(jpeg, case["grid"]), picture=key)
            frames[round(seconds * 20)] = readings[key]
        rows.append(row)
    calls = Counter(row["tool"] for row in rows)
    require(calls["skip"] == official["cadence_stats"]["skipped"]
            and game["frame_hashes"] == dict(frames=steps, jpeg_bytes=sum(r["image_bytes"] for r in rows)),
            "Inconsistent action or camera totals")
    card = dict(notebook=notebook, seed=case["seed"], steps=steps, pictures=len(frames), receipts=steps - 1,
                browser=official["render_stats"]["browser"], first=frames[1]["picture"], calls=dict(calls),
                longest_ms=max(row["relay_ms"] for row in rows), input_timeouts=official["render_stats"]["input_timeouts"],
                evidence={key: boards.digest(folder / key) for key in boards.FILES},
                **results(rows, frames, case["grid"]))
    return card, rows, frames


def compare(lab, benchmarks):
    from kaggle_evaluation.core.relay import Client

    fixture = run_path(str(Path(__file__).with_name("play.py")))
    sys.path.insert(0, str(benchmarks / "board-starts"))
    import compare as boards
    from play import fingerprint

    plan = boards.read(lab / "freeze.json")
    require(all(plan[k] == value for k, value in fixture["sources"](benchmarks).items())
            and plan["notebooks"]["parent"] == fixture["PARENT"] != plan["notebooks"]["trial"]
            and plan["thresholds"] == fixture["THRESHOLDS"]
            and list(plan["cases"]) == ["click", "drag"], "Different experiment")
    reader = run_path(str(benchmarks / boards.CAMERA))["camera_turns"]
    camera = partial(reader, serialize=partial(Client.serialize_request, None))
    games, prefixes = {}, {}
    for name, case in plan["cases"].items():
        pair, rows, frames = {}, {}, {}
        config = fixture["layout"](name)
        order = ["parent", "trial"] if name == "click" else ["trial", "parent"]
        require(case["game"] == "tiles" and case["date"] == fixture["DATE"] and case["salt"] == fixture["SALT"]
                and fingerprint(lab / "kits" / name) == case["kit"]
                and case["seed"] == crc32((case["salt"] + ":tiles").encode())
                and case["grid"] == fixture["CASES"][name] and case["order"] == order
                and all(case[k] == config[k] for k in ("controls", "description"))
                and case["viewport"] == [640, 400] and case["seconds"] == 30, "Different course")
        for role in ("parent", "trial"):
            folder = lab / "pairs" / (name + "-" + role) / "game"
            pair[role], rows[role], frames[role] = verify(folder, case, plan["notebooks"][role], boards, camera)
        require(all(pair["trial"][k] == pair["parent"][k] for k in ("seed", "first", "steps", "browser")),
                "Different openings")
        for old, new in zip(rows["parent"], rows["trial"], strict=True):
            tick = old["frame"]
            require(all(frames["parent"][i]["picture"] == frames["trial"][i]["picture"]
                        for i in range(tick - 3, tick + 1)), "Different pictures before change")
            if (old["tool"], old["params"]) != (new["tool"], new["params"]):
                break
        prefixes[name] = tick
        games[name] = pair
        print(name, pair["parent"]["verified"], pair["trial"]["verified"], "matching pictures", tick)
    totals = {key: sum(run[key] for pair in games.values() for run in pair.values())
              for key in ("steps", "pictures", "receipts", "input_timeouts")}
    require(tuple(totals.values()) == (596, 2384, 592, 0), "Incomplete comparison")
    limits = plan["thresholds"]
    passed = all(pair["trial"]["verified"] >= limits["minimum"]
                 and pair["trial"]["verified"] - pair["parent"]["verified"] >= limits["gain"]
                 and pair["trial"]["invalid"] == limits["invalid"]
                 and pair["trial"]["input_timeouts"] == limits["input_timeouts"] for pair in games.values())
    return dict(freeze_sha256=boards.digest(lab / "freeze.json"), games=games, totals=totals,
                matching_pictures=prefixes, passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Use assertions")
    sys.path.insert(0, str(args.kit.resolve()))
    report = compare(args.lab.resolve(), args.benchmarks.resolve())
    from play import save
    save(args.output, report)
    if not report["passed"]:
        raise SystemExit("Course thresholds missed")
