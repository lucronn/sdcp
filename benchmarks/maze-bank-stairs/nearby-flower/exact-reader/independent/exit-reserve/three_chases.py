"""Price the installed player's first chase at three previously published maze junctions."""
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

from build import PARENT
from replay_prefix import load_player

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[4]
PICTURES = run_path(str(HERE.parent / "late-return/verify_run.py"))


def study(notebook, official, runtime):
    assert sha256(notebook.read_bytes()).hexdigest() == PARENT
    agent = load_player(notebook, official, runtime)
    cases = {}
    for month, frame, reference, captured_in in (
        ("November", 1524, HERE.parent / "mac/november-selected.tar.xz", HERE.parent / "mac/november-trial.tar.xz"),
        ("June", 3864, HERE.parent / "mac/june-selected.tar.xz", HERE.parent / "mac/june-selected.tar.xz"),
        ("July", 7072, BENCH / "maze-flower-on-battery-route/current-notebook/mac/2026-07-23-selected.tar.xz", None),
    ):
        with tarfile.open(reference) as tape:
            rows = list(map(json.loads, tape.extractfile("turns.jsonl")))
        i = next(i for i, row in enumerate(rows) if row["frame"] == frame)
        row = rows[i]
        if captured_in is not None:
            with tarfile.open(captured_in) as tape:
                jpeg = tape.extractfile(f"fork-{frame}.jpg").read()
        else:
            jpeg = (BENCH / "maze-flower-rescue/floor-49-junction.jpg").read_bytes()
        assert sha256(jpeg).hexdigest() == row["image_sha256"]
        grid, hud = PICTURES["read_picture"](BytesIO(jpeg))
        assert grid == row["maze_tiles"] and hud == row["hud"]
        at, stairs, charge = grid.index("@"), grid.index(">"), hud["battery"]
        walls = tuple(c == "#" for c in grid)
        batteries = tuple(i for i, c in enumerate(grid) if c == "b")
        flowers = [i for i, c in enumerate(grid) if c == "f"]
        reserve, exit_key, refill = agent.dungeon_charge_plan(walls, batteries, at, stairs, charge)
        rescue = agent.rescue_flower(list(grid), at, stairs, charge, {}, minimum_chance=.55)
        assert row["tool"] == "press_key" and row["params"]["key"] == rescue
        assert agent.viable_rescue_step(list(grid), walls, batteries, at, stairs, charge, reserve, exit_key, rescue) == exit_key
        blocked = tuple(2 if i == stairs else int(c == "#") for i, c in enumerate(grid))
        moves, possible = agent.flower_intercept_board(blocked)
        forecast = {}
        for key in (rescue, exit_key):
            dest = next(dest for dest, arrow in moves[at] if arrow == key)
            forecast[key] = [round(max(possible(dest, flower, h) for flower in flowers), 4) for h in range(1, 6)]
        arrows = 0
        for before, after in pairwise(rows[i:]):
            assert after["frame"] == before["frame"] + 4 and PICTURES["receipt"](after, before)
            arrows += before["tool"] == "press_key" and before["key"].startswith("Arrow")
            later = after.get("hud")
            if not later:
                continue
            if later["floor"] != hud["floor"] or later["nutrients"] > hud["nutrients"] or later["battery"] == 0:
                break
        else:
            raise ValueError("The archived game ended before an outcome")
        cases[month] = dict(frame=frame, picture=row["image_sha256"], hud=hud,
                            exit_reserve=reserve, exit_arrow=exit_key, affordable_battery_arrow=refill,
                            installed_chase=rescue, modeled_by_horizon=forecast,
                            observed=dict(frame=after["frame"], elapsed_s=round(after["seconds"]-row["seconds"], 1),
                                          arrows=arrows, **later))
    return cases


if __name__ == "__main__":
    print(json.dumps(study(*(Path(s).resolve() for s in sys.argv[1:])), indent=2))
