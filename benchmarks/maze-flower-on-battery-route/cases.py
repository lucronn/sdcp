"""Exercise the real price and chase functions against the two stored decision boards."""

import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def row_at(folder, frame):
    game = json.loads(
        gzip.decompress((HERE.parent / folder / "run.json.gz").read_bytes())
    )
    return next(row for row in game["turns"] if row["frame"] == frame)


def check(project, kit, expected_agent=None):
    identity = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((project / "agent.py").read_bytes()).hexdigest() == (
        expected_agent or identity["candidate_agent"]
    )
    sys.path[:0] = [str(project), str(kit)]
    import agent

    cases = {}
    for day, folder, frame, expected in (
        ("april", "maze-week-later/2026-04-24-trial", 9744, "ArrowRight"),
        ("july", "maze-july-board-filter/july", 7072, "ArrowDown"),
    ):
        row = row_at(folder, frame)
        cells = list(row["maze_tiles"])
        charge = row["hud"]["battery"]
        at, stairs = cells.index("@"), cells.index(">")
        batteries = tuple(i for i, c in enumerate(cells) if c == "b")
        walls = tuple(c == "#" for c in cells)
        reserve, first, _ = agent.dungeon_charge_plan(
            walls, batteries, at, stairs, charge
        )
        proposed = agent.rescue_flower(
            cells, at, stairs, charge, {}, minimum_chance=0.55
        )
        chosen = agent.viable_rescue_step(
            cells, walls, batteries, at, stairs, charge, reserve, first, proposed
        )
        assert first == row["key"] and chosen == expected
        cases[day] = dict(
            frame=frame,
            picture=row["image_sha256"],
            charge=charge,
            exit_reserve=reserve,
            parent=first,
            chase=proposed,
            candidate=chosen,
        )
        if day == "april":
            reference = cells, batteries, at, at + 1, stairs, charge

    cells, batteries, at, dest, stairs, charge = reference
    test = agent.flower_on_battery_route
    assert test(*reference)
    checks = {}
    no_batteries = ["." if c == "b" else c for c in cells]
    checks["no batteries"] = test(no_batteries, (), at, dest, stairs, charge)
    checks["step away from flower"] = test(cells, batteries, at, at - 1, stairs, charge)
    checks["battery on the last unit of charge"] = test(
        cells, batteries, at, dest, stairs, 6
    )
    off_route = cells.copy()
    off_route[batteries[1]] = "."
    checks["other pictured batteries only"] = test(
        off_route, (batteries[0], batteries[-1]), at, dest, stairs, charge
    )
    incomplete = cells.copy()
    incomplete[-1] = "?"
    checks["unread tile"] = test(incomplete, batteries, at, dest, stairs, charge)
    empty = ["." if c == "f" else c for c in cells]
    checks["flowers absent"] = test(empty, batteries, at, dest, stairs, charge)
    isolated = list("#" * 600)
    isolated[31:38] = "@.f>..b"
    checks["refill across the stairs"] = test(isolated, (37,), 31, 32, 34, 15)
    room = ["#" if i % 30 in (0, 29) or i // 30 in (0, 19) else "." for i in range(600)]
    room[155], room[161], room[163], room[500] = "@", "f", "b", ">"
    checks["distant moving flower on an open route"] = test(
        room, (163,), 155, 156, 500, 14
    )
    assert not any(checks.values()), checks
    return dict(boards=cases, withheld=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument(
        "--agent-sha", help="Expected source digest for a later notebook build"
    )
    args = parser.parse_args()
    print(
        json.dumps(
            check(args.project.resolve(), args.kit.resolve(), args.agent_sha), indent=2
        )
    )
