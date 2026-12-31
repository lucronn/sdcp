"""Check the installed maze navigator at the recorded battery fork and nearby catches."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HELPERS = "c08d12ad8f7ae0712f0aaafca6d6edc94589cdd2cc94fb2bad65e974ec17af08"
PARENT = "f7baaee94344418621f76defae159876c75f03234fb5fad3b981a8e9e7b7a2a2"
REPORTS = {
    "pair2-trial": "673bbd6c18571bbcc9e928d173084285a0703f027ae451268c1ca22ed351da5a",
    "pair3-trial": "c7b8b23e0f627a8329d7de13c5a9f9c9797e00bf098e24881b930921fb07f8a4",
}


def evidence(root, name):
    data = (root / f"{name}.json").read_bytes()
    assert sha256(data).hexdigest() == REPORTS[name]
    report = json.loads(data)
    raw = gzip.decompress((root / "records" / name / "turns.jsonl.gz").read_bytes())
    assert sha256(raw).hexdigest() == report["files"]["turns.jsonl"]
    rows = {row["frame"]: row for row in map(json.loads, raw.splitlines())}
    assert report["notebook"] == PARENT and len(rows) == report["replayed"] == 1199
    return rows


def direct_cases(agent, helpers, row):
    results = {}

    def case(name, expected="ArrowLeft", *, charge=29, key="ArrowLeft", edits=None):
        cells = helpers["tiles"](row, edits)
        actual = agent.flower_exit_step(cells, 458, 342, charge, key)
        assert actual == expected, (name, actual, expected)
        results[name] = actual

    case("corridor", "ArrowRight")
    case("exact_deficit", "ArrowRight", charge=28)
    case("too_far", charge=27)
    case("low_charge", charge=10)
    case("enough_charge", charge=38)
    case("missing_charge", charge=None)
    case("no_proposal", None, key=None)
    case("already_toward_exit", "ArrowRight", key="ArrowRight")
    case("wall", "ArrowUp", key="ArrowUp")
    case("no_battery", edits={134: "."})
    case("no_flowers", edits={202: ".", 280: ".", 473: "."})
    case("unknown", edits={13: "?"})
    case("duplicate_player", edits={433: "@"})
    case("missing_stairs", edits={342: "."})
    case("branch", edits={433: "."})
    case("blocked", edits={463: "#"})
    case("even_distance", edits={473: ".", 472: "f"})
    case("tie", edits={95: "f"})
    case("shorter_corridor", "ArrowRight", edits={473: ".", 471: "f"})
    for tile in (457, 459):
        for item in "bf":
            case(f"adjacent_{tile}_{item}", edits={tile: item})
    cells = helpers["tiles"](row)
    mirrored = [tile for i in range(0, len(cells), 30) for tile in reversed(cells[i:i+30])]
    result = agent.flower_exit_step(mirrored, mirrored.index("@"), mirrored.index(">"), 29, "ArrowRight")
    assert result == "ArrowLeft"
    results["mirrored"] = result
    return results


def evaluate(args):
    script = args.benchmarks / "maze-retry-charge/test_reserve.py"
    assert sha256(script.read_bytes()).hexdigest() == HELPERS
    helpers = run_path(str(script))
    opening = args.benchmarks / "round-entry/single-opening/opening.py"
    assert sha256(opening.read_bytes()).hexdigest() == helpers["OPENING"]
    run_path(str(opening))["installed"](args)
    import agent

    root = args.benchmarks / "maze-wall-waits"
    rows = evidence(root, "pair3-trial")
    earlier = evidence(root, "pair2-trial")
    row = rows[820]
    cells = helpers["tiles"](row)
    assert row["key"] == "ArrowLeft" and cells.index("@") == 458 and cells.index(">") == 342
    paths = agent.dungeon_routes(cells, 458)
    assert paths[342] == (38, "ArrowRight") and paths[473] == (15, "ArrowRight")
    assert agent.dungeon_charge_plan(bytes(c == "#" for c in cells), (134,), 458, 342, 29) == (
        -1, None, "ArrowLeft")
    assert [rows[n]["hud"]["battery"] for n in (820, 2376, 3720)] == [29, 27, 31]
    control = args.pin == PARENT
    results = {}

    def check(name, actual, expected):
        assert name not in results and actual == expected, (name, actual, expected)
        results[name] = actual

    def turn(nav, record, *, clock=None, **changes):
        # The shared helper defaults to a 600-second recording. These games lasted 240 seconds.
        info = dict(remaining_s=240 - record["seconds"])
        info.update(clock or {})
        return helpers["decision"](nav, record, clock=info, **changes)

    def approach(data, start, end):
        nav = helpers["navigator"](agent, data[start - 4], False)
        for frame in range(start, end, 4):
            assert turn(nav, data[frame]) == (data[frame]["key"] or "skip"), frame
        assert nav.room_memory.visit
        return nav

    def fork(name, expected="ArrowLeft", *, frame=820, **changes):
        nav = approach(rows, frame - 56, frame)
        check(name, turn(nav, rows[frame], **changes), expected)
        return nav

    changed = "ArrowLeft" if control else "ArrowRight"
    nav = fork("first_fork", changed)
    check("pending", turn(nav, rows[824]), "ArrowLeft" if control else "skip")
    # The changed first step lands on 459. Put the flower next to the new landing.
    edits = {} if control else {457: ".", 459: "@", 460: "f", 474: "."}
    check("confirmed_landing", turn(nav, rows[828], edits=edits), "skip" if control else "ArrowRight")
    fork("insufficient_charge", frame=2376)
    fork("third_approach", changed, frame=3720)
    fork("exact_deficit", changed, hud=dict(row["hud"], battery=28))
    fork("affordable_exit", "ArrowRight", hud=dict(row["hud"], battery=38))
    fork("station_on_route", "ArrowRight", edits={464: "b"})
    fork("even_distance", edits={473: ".", 472: "f"})
    fork("tied_flowers", edits={95: "f"})
    fork("missing_flower", edits={473: "."})
    fork("broken_passage", edits={463: "#"})
    fork("unknown", edits={13: "?"})
    fork("missing_hud", "skip", hud={})
    fork("inconsistent_score", hud=dict(row["hud"], score=0))
    for item in "bf":
        fork("left_" + item, edits={457: item})
        fork("right_" + item, "ArrowRight", edits={459: item})
    for field, value in dict(ok=False, dropped=True, refused=True, notice="late", error="failed",
                             replaced=True, frame=816, run_frame=816, received_frame=821, tool="wait").items():
        fork("receipt_" + field, receipt={field: value})
    for field, value in dict(fps=24, grid_frames=3, width=1599, height=999, remaining_s=0).items():
        fork("clock_" + field, clock={field: value})

    nav = approach(earlier, 2620, 2668)
    assert earlier[2668]["maze_tiles"][160] == "f"
    assert [earlier[n]["hud"]["battery"] for n in (2668, 2676)] == [5, 15]
    assert [earlier[n]["hud"]["nutrients"] for n in (2668, 2676)] == [24, 25]
    for frame in (2668, 2672, 2676):
        record = earlier[frame]
        check(f"close_catch_{frame}", turn(nav, record), record["key"] or "skip")
    direct = {} if control else direct_cases(agent, helpers, row)
    return dict(notebook=args.pin, cases=len(results) + len(direct), results=results, direct=direct)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
