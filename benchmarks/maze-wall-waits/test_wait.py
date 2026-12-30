"""Exercise the installed wall-wait policy on pictured turns and controlled changes."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


HELPERS = "c08d12ad8f7ae0712f0aaafca6d6edc94589cdd2cc94fb2bad65e974ec17af08"
TRIAL = "eeaa9125ea837ea068c560bcf0f92a71e49ac3c66c42223d8eed6f5dda46bf0f"


def evidence(root):
    data = (root / "trial.json").read_bytes()
    assert sha256(data).hexdigest() == TRIAL
    report = json.loads(data)
    raw = gzip.decompress((root / "records/trial/turns.jsonl.gz").read_bytes())
    assert sha256(raw).hexdigest() == report["files"]["turns.jsonl"]
    rows = {row["frame"]: row for row in map(json.loads, raw.splitlines())}
    assert len(rows) == report["replayed"] == 2999
    assert rows[6960]["maze_tiles"] == rows[9644]["maze_tiles"]
    assert rows[7232]["hud"]["floor"] == 12 and rows[7232]["hud"]["battery"] == 0
    assert rows[9756]["key"] == "ArrowRight" and rows[9756]["maze_tiles"][350] == "#"
    assert rows[9756]["maze_tiles"].index("@") == rows[9764]["maze_tiles"].index("@") == 349
    assert [rows[n]["hud"]["battery"] for n in (9756, 9764)] == [9, 8]
    return rows, report["notebook"]


def evaluate(args):
    root = args.benchmarks / "maze-retry-charge"
    script = root / "test_reserve.py"
    assert sha256(script.read_bytes()).hexdigest() == HELPERS
    helpers = run_path(str(script))
    opening = args.benchmarks / "round-entry/single-opening/opening.py"
    assert sha256(opening.read_bytes()).hexdigest() == helpers["OPENING"]
    run_path(str(opening))["installed"](args)
    import agent

    rows, parent = evidence(root)
    tiles, decision = helpers["tiles"], helpers["decision"]
    results = {}
    expected = "ArrowRight" if args.pin == parent else "ArrowDown"

    def check(name, actual, wanted):
        assert name not in results and actual == wanted, (name, actual, wanted)
        results[name] = actual

    row = rows[9756]
    cells = tiles(row)
    player, stairs = cells.index("@"), cells.index(">")
    walls = bytes(c == "#" for c in cells)
    batteries = tuple(i for i, c in enumerate(cells) if c == "b")
    routes = agent.dungeon_routes(cells, player)
    assert min(distance for tile, (distance, _) in routes.items() if cells[tile] == "f") == 4
    assert agent.dungeon_charge_plan(walls, batteries, player, stairs, 9)[:2] == (3, "ArrowDown")
    assert agent.dungeon_charge_plan(walls, batteries, player, stairs, 8)[0] == 2

    def route(name, wanted="ArrowRight", *, edits=None, charge=9, target=1, protect=True, key="ArrowRight"):
        reserves = agent.MazeReserves()
        reserves.target = target
        actual = reserves.route(tiles(row, edits), player, stairs, charge, key, {}, protect=protect)
        check("route_" + name, actual, wanted)

    route("wall", expected)
    route("unconfirmed", protect=False)
    route("missing_target", None, target=None)
    route("larger_target", target=2)
    route("surplus", charge=10)
    route("unavailable", charge=8)
    route("unknown", edits={347: "?"})
    route("duplicate_player", edits={347: "@"})
    route("duplicate_exit", edits={347: ">"})
    route("no_key", None, key=None)
    route("ordinary_step", "ArrowLeft", key="ArrowLeft")
    route("exit_step", "ArrowDown", key="ArrowDown")
    route("different_wall", edits={319: "#"})
    route("upward_wait", "ArrowUp" if args.pin == parent else "ArrowDown", edits={319: "#"}, key="ArrowUp")
    route("flower_two_away", edits={347: "f"})
    route("flower_three_away", edits={345: ".", 346: "f"})
    route("flower_five_away", edits={345: ".", 344: "f"})
    route("battery_step", edits={350: "b"})
    for index, arrow in ((319, "ArrowUp"), (348, "ArrowLeft"), (379, "ArrowDown")):
        route(f"flower_{index}", arrow, edits={index: "f"})
        route(f"battery_{index}", edits={index: "b"})

    # A real blocked Up cost one unit, then Down caught the flower on the next move.
    useful = tiles(rows[312])
    origin = useful.index("@")
    assert useful[origin - 30] == "#" and useful[origin + 31] == "f"
    assert rows[320]["maze_tiles"][origin + 30] == "f"
    assert [rows[n]["hud"]["battery"] for n in (312, 320, 328)] == [16, 15, 25]
    assert [rows[n]["hud"]["nutrients"] for n in (312, 320, 328)] == [1, 1, 2]
    reserves = agent.MazeReserves()
    reserves.target = 1
    for frame in (312, 320):
        turn = rows[frame]
        board = tiles(turn)
        key = reserves.route(board, board.index("@"), board.index(">"), turn["hud"]["battery"],
                             turn["key"], {}, protect=True)
        check(f"harvest_{frame}", key, turn["key"])

    def retry(name, wanted="ArrowRight", **changes):
        nav = helpers["navigator"](agent, rows[9640], True)
        nav.room_memory.reserves.deplete((12, rows[6960]["maze_tiles"]))
        for frame in range(9644, 9756, 4):
            turn = rows[frame]
            assert decision(nav, turn) == (turn["key"] or "skip"), frame
        assert nav.room_memory.visit and nav.room_memory.reserves.target == 1
        check("retry_" + name, decision(nav, row, **changes), wanted)
        return nav

    nav = retry("wall", expected)
    check("pending", decision(nav, rows[9760]), "skip")
    # Place a new flower directly below the respective landing to test reconsideration.
    landing = {379: "f"} if args.pin == parent else {349: ".", 379: "@", 409: "f"}
    check("new_flower", decision(nav, rows[9764], edits=landing), "ArrowDown")
    retry("two_away", edits={347: "f"})
    retry("adjacent_flower", "ArrowLeft", edits={348: "f"})
    retry("adjacent_battery", edits={348: "b"})
    retry("unknown", edits={347: "?"})
    retry("more_charge", hud=dict(row["hud"], battery=10))
    retry("missing_hud", "skip", hud={})
    retry("wrong_score", hud=dict(row["hud"], score=0))
    for field, value in dict(ok=False, dropped=True, refused=True, notice="late", error="failed",
                             replaced=True, frame=9752, run_frame=9752, received_frame=9757, tool="wait").items():
        retry("receipt_" + field, receipt={field: value})
    for field, value in dict(width=1599, height=999, grid_frames=3, fps=24, remaining_s=0).items():
        retry("clock_" + field, clock={field: value})

    for name, charge, edits, wanted in (
        ("exact", 3, {}, "ArrowUp"),
        ("short", 2, {}, "ArrowLeft"),
        ("flower", 3, {551: "f"}, "ArrowLeft"),
        ("battery", 3, {550: "b"}, "ArrowLeft"),
        ("unknown", 3, {550: "?"}, "ArrowLeft"),
    ):
        board = tiles(rows[9812], edits)
        key = agent.last_charge_stairs(board, board.index("@"), board.index(">"), charge, "ArrowLeft")
        check("stairs_" + name, key, wanted)
    return dict(notebook=args.pin, cases=len(results), results=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
