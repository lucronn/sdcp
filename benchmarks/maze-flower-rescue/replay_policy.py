"""Replay the frozen participant and log potential overrides along the selected trajectory."""

from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def compare(runtime, official, archive):
    sys.path[:0] = [str(runtime), str(official), str(archive / "maze-retry-stairs")]
    import agent
    from replay import game, replay

    ids = json.loads((HERE / "identity.json").read_bytes())
    assert (
        sha256((runtime / "agent.py").read_bytes()).hexdigest()
        == ids["candidate_agent"]
    )
    control = archive / "maze-next-floor"
    july = archive / "maze-flower-response/july-control"
    sources = {
        "april": (
            control / "april-control-repeat",
            [
                archive / "maze-flower-response/april",
                archive / "maze-flower-reserve/april",
            ],
        ),
        "september": (
            control / "september-control-repeat",
            [archive / "maze-flower-reserve/september"],
        ),
        "july": (july, [july]),
    }
    report = {}
    decide = agent.viable_rescue_step
    cases = json.loads((HERE / "results.json").read_bytes())["events"]
    for day, (baseline, donors) in sources.items():
        actual = replay(agent.DungeonNavigator(), baseline, donors)
        changes = []
        current = None
        navigator = agent.DungeonNavigator()
        move = navigator.step

        def step(obs, **kw):
            nonlocal current
            current = obs.frame
            return move(obs, **kw)

        @wraps(decide)
        def on_selected(
            cells, walls, batteries, player, stairs, charge, exit_charge, first, rescue
        ):
            chosen = decide(
                cells,
                walls,
                batteries,
                player,
                stairs,
                charge,
                exit_charge,
                first,
                rescue,
            )
            if chosen != rescue:
                changes.append(
                    dict(
                        frame=current,
                        charge=charge,
                        exit_charge=exit_charge,
                        rescue=rescue,
                        preferred=chosen,
                    )
                )
            return rescue

        navigator.step = step
        agent.viable_rescue_step = on_selected
        try:
            reference = replay(navigator, baseline, donors)
        finally:
            agent.viable_rescue_step = decide
        events = []
        rows = {row["frame"]: row for row in game(baseline)["turns"]}
        for case in cases[day]:
            row = rows[case["frame"]]
            assert (
                row["image_sha256"] == case["picture"]
                and row["params"]["key"] == case["key"]
            )
            cells = row["maze_tiles"]
            player, stairs = cells.index("@"), cells.index(">")
            walls = tuple(t == "#" for t in cells)
            batteries = tuple(i for i, tile in enumerate(cells) if tile == "b")
            charge = row["hud"]["battery"]
            budget, first, _ = agent.dungeon_charge_plan(
                walls, batteries, player, stairs, charge
            )
            assert budget == case["current_best"]
            chosen = decide(
                cells,
                walls,
                batteries,
                player,
                stairs,
                charge,
                budget,
                first,
                case["key"],
            )
            events.append(
                dict(
                    frame=case["frame"],
                    original=case["key"],
                    proposed=chosen,
                    actual_original_outcome=case["outcome"],
                )
            )
        report[day] = dict(
            ordinary=actual,
            selected_trajectory=reference,
            proposed_changes=changes,
            historical_cases=events,
        )
    return report


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(s).resolve() for s in sys.argv[1:])), indent=2))
