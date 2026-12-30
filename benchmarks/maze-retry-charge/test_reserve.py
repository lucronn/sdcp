"""Check installed maze decisions on the published retry and controlled variants."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
REPORT = "03296ba401bc6a95e3f194ea26a7555ef57c56ede14c2977394559479f82a337"
PARENT = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"


def evidence(benchmarks):
    root = benchmarks / "maze-return-stairs"
    data = (root / "parent.json").read_bytes()
    assert sha256(data).hexdigest() == REPORT
    report = json.loads(data)
    folder = root / "records/parent"
    raw = gzip.decompress((folder / "turns.jsonl.gz").read_bytes())
    jpeg = (folder / "peak.jpg").read_bytes()
    assert sha256(raw).hexdigest() == report["files"]["turns.jsonl"]
    rows = {row["frame"]: row for row in map(json.loads, raw.splitlines())}
    assert report["notebook"] == PARENT and len(rows) == report["replayed"] == 2999
    assert sha256(jpeg).hexdigest() == report["peak"]["sha256"] == rows[9868]["image_sha256"]
    assert rows[6960]["maze_tiles"] == rows[9644]["maze_tiles"]
    assert rows[7232]["hud"]["floor"] == 12 and rows[7232]["hud"]["battery"] == 0
    assert rows[9652]["key"] == rows[9868]["key"] == "ArrowLeft"
    return rows, jpeg


def tiles(row, edits=None):
    cells = list(row["maze_tiles"])
    for index, value in (edits or {}).items():
        cells[index] = value
    return cells


def reserve_cases(agent, rows, control):
    results = {}
    row = rows[9652]
    reserves = agent.MazeReserves()
    reserves.deplete((12, rows[6960]["maze_tiles"]))
    reserves.enter((12, rows[9644]["maze_tiles"]))
    assert reserves.target == 1
    options = {} if control else dict(protect=True)

    def case(name, expected, *, frame=9652, proposed="ArrowLeft", charge=16, edits=None, protect=True):
        cells = tiles(rows[frame], edits)
        player, stairs = cells.index("@"), cells.index(">")
        actual = reserves.route(cells, player, stairs, charge, proposed, {}, **(options if protect else {}))
        assert actual == expected, (name, actual, expected)
        results[name] = actual

    for frame, budget, future in ((9652, 3, 1), (1980, 4, 2)):
        before = tiles(rows[frame])
        walls = bytes(t == "#" for t in before)
        batteries = tuple(i for i, t in enumerate(before) if t == "b")
        player, stairs = before.index("@"), before.index(">")
        charge = rows[frame]["hud"]["battery"]
        landing = next(i for i, key in agent.dungeon_passages(walls)[player] if key == rows[frame]["key"])
        assert before[landing] == "."
        assert agent.dungeon_charge_plan(walls, batteries, player, stairs, charge)[0] == budget
        assert agent.dungeon_charge_plan(walls, batteries, landing, stairs, charge - 1)[0] == future

    assert row["hud"]["battery"] == 16 and row["maze_tiles"].index("@") == 367
    case("remembered", "ArrowLeft" if control else "ArrowUp")
    case("default_route", "ArrowLeft", protect=False)
    case("two_remaining", "ArrowDown", frame=1980, proposed=rows[1980]["key"])
    case("equal_route", "ArrowRight", proposed="ArrowRight")
    case("more_charge", "ArrowLeft", charge=18)
    case("adjacent_flower", "ArrowDown", edits={397: "f"})
    case("battery_step", "ArrowLeft", edits={366: "b"})
    case("unknown_cell", "ArrowLeft", edits={336: "?"})
    case("no_proposal", None, proposed=None)
    case("depleted", None, charge=0)
    case("too_many_batteries", None, edits={315: "b", 316: "b", 317: "b"})
    case("reserve_unavailable", "ArrowLeft", frame=9660, charge=15)
    reserves.target = 2
    case("existing_target", "ArrowUp")
    reserves.reset_chain()
    case("missing_target", None)
    return results


def observation(row, image=b""):
    from gga.protocol import Observation

    info = dict(width=1600, height=1000, fps=row["fps"], grid_frames=row["grid_frames"],
                remaining_s=600 - row["seconds"])
    return Observation(image=image, elapsed_s=row["seconds"], frame=row["frame"],
                       info=info, last_action=dict(row["previous"]))


def navigator(agent, prior, retry):
    nav = agent.DungeonNavigator()
    if retry:
        nav.choose_retry()
    if prior:
        nav.room_memory.observe(tiles(prior), prior["hud"], observation(prior),
                                (nav.setting, nav.use_charge_route), True)
    return nav


def decision(nav, row, *, edits=None, hud=None, receipt=None, clock=None):
    # Isolate the policy at its decoded scene cache. The original JPEG is tested separately.
    obs = observation(row)
    obs.last_action.update(receipt or {})
    obs.info.update(clock or {})
    nav.last_image = obs.image
    nav.last_scene = tiles(row, edits), dict(row["hud"] if hud is None else hud)
    action = nav.step(obs)
    assert action.tool in ("press_key", "skip") and not action.meta
    return action.params.get("key", action.tool)


def navigation_cases(agent, rows, jpeg, control):
    results = {}

    def check(name, actual, expected):
        assert actual == expected, (name, actual, expected)
        results[name] = actual

    def fork(name, expected="ArrowLeft", *, remembered=True, **changes):
        nav = navigator(agent, rows[9640], True)
        if remembered:
            nav.room_memory.reserves.deplete((12, rows[6960]["maze_tiles"]))
        prefix = [decision(nav, rows[frame]) for frame in (9644, 9648)]
        assert prefix == ["ArrowUp", "skip"]
        assert nav.room_memory.reserves.target == (1 if remembered else None)
        check("fork_" + name, decision(nav, rows[9652], **changes), expected)
        return nav

    row = rows[9868]
    nav = navigator(agent, rows[9864], True)
    original = nav.step(observation(row, jpeg))
    assert nav.last_scene == (tiles(row), row["hud"])
    check("original_jpeg", original.params["key"], row["key"])

    def stairs(name, expected="ArrowLeft", *, charge=3, retry=True, prior=True, food=17, **changes):
        nav = navigator(agent, rows[9864] if prior else None, retry)
        hud = dict(row["hud"], battery=charge, nutrients=food, score=13 * food)
        changes.setdefault("hud", hud)
        check("stairs_" + name, decision(nav, row, **changes), expected)

    redirect = "ArrowLeft" if control else "ArrowUp"
    nav = fork("remembered", redirect)
    check("fork_pending", decision(nav, rows[9656]), "skip")
    # Move the marker to the chosen landing, holding the other observed tiles fixed.
    landing = {} if control else {366: ".", 337: "@"}
    check("fork_recheck", decision(nav, rows[9660], edits=landing), "ArrowLeft" if control else "ArrowRight")
    fork("first_visit", remembered=False)
    fork("adjacent_battery", edits={366: "b"})
    fork("adjacent_flower", "ArrowDown", edits={397: "f"})
    fork("unknown", edits={336: "?"})
    stairs("three", redirect)
    stairs("two", redirect, charge=2, edits={525: ".", 524: ">"})
    stairs("one", "ArrowLeft" if control else "ArrowRight", charge=1, edits={525: ".", 554: ">"})
    stairs("equal_route", edits={525: ".", 521: ">"})
    stairs("short", charge=2)
    stairs("surplus", charge=4)
    stairs("first_attempt", "ArrowDown", retry=False)
    stairs("missing_visit", prior=False)
    stairs("equal_food", food=13)
    stairs("unknown", edits={336: "?"})
    stairs("blocked", edits={523: "#", 554: "#"})
    for symbol in "bf":
        stairs("adjacent_" + symbol, edits={552: symbol})
        stairs("reachable_" + symbol, edits={550: symbol})

    for probe, frame in ((fork, 9652), (stairs, 9868)):
        probe("missing_hud", "skip", hud={})
        probe("inconsistent_score", hud=dict(rows[frame]["hud"], battery=16 if frame == 9652 else 3, score=0))
        for field, value in dict(ok=False, dropped=True, error="failed", notice="late", replaced=True,
                                 refused=True, frame=frame - 4, received_frame=frame + 1,
                                 run_frame=frame - 4, tool="wait").items():
            probe("receipt_" + field, receipt={field: value})
        for field, value in dict(grid_frames=3, fps=24, width=1599, height=999).items():
            probe("clock_" + field, clock={field: value})
    return results


def evaluate(args):
    helper = args.benchmarks / "round-entry/single-opening/opening.py"
    assert sha256(helper.read_bytes()).hexdigest() == OPENING
    installed = run_path(str(helper))["installed"](args)
    import agent

    rows, jpeg = evidence(args.benchmarks)
    control = args.pin == PARENT
    reserve = reserve_cases(agent, rows, control)
    navigation = navigation_cases(agent, rows, jpeg, control)
    return dict(notebook=args.pin, agent=installed["modules"]["agent.py"], source=REPORT,
                cases=len(reserve) + len(navigation), reserve=reserve, navigation=navigation)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "kit", "build"):
        parser.add_argument(key, type=lambda path: Path(path).resolve())
    parser.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(evaluate(parser.parse_args()), indent=2, allow_nan=False))
