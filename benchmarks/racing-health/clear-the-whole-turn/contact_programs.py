"""Reconcile edge contacts on every eligible turn with both released recordings."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "visible-lookahead"))
from pair import inspect, read, save


def projected_path(agent, mask, player, obs, speed, directions):
    x, y, _ = player
    cadence = obs.info["grid_frames"]
    for tick in range(obs.frame, obs.frame + cadence):
        x, y = agent.track_position_at_tick(x, y, obs.program, tick)
    samples = []
    for tick, direction in enumerate(directions, cadence + 1):
        x = min(
            247, max(8, x + agent.TRACK_SPEED * ((direction == 2) - (direction == 1)))
        )
        y = min(
            249, max(8, y + agent.TRACK_SPEED * ((direction == 4) - (direction == 3)))
        )
        row = y - round(tick * speed)
        body = mask.crop((x - 8, row - 8, x + 9, row + 9))
        side = mask.crop((x - 9, row - 8, x + 10, row + 9))
        samples.append("B" if body.getbbox() else "E" if side.getbbox() else ".")
    return "".join(samples)


def race_events(folder, builds, agent, previous=None):
    old = previous is not None
    function = "side_clear_ticks" if old else "racing_side_contacts"
    trace = getattr(agent, function)
    choose = agent.Agent.step
    prior = {r["frame"]: r for r in previous} if old else {}
    events, paths = [], []
    decisions = []
    prefer = getattr(agent, "keep_wider_racing_turn", None)

    def compare(x, center, ordinary, wider, sustained, wider_clear):
        use = prefer(x, center, ordinary, wider, sustained, wider_clear)
        scores = [agent.racing_scored_ticks(x, p, center) for p in (ordinary, wider)]
        decisions.append((use, scores, (sustained, wider_clear)))
        return use

    def side(mask, player, obs, speed, directions):
        value = trace(mask, player, obs, speed, directions)
        paths.append((mask, player, obs, speed, directions, value))
        return value

    def step(player, obs, tools):
        paths.clear()
        decisions.clear()
        reply = choose(player, obs, tools)
        if (old and obs.frame not in prior) or (not old and not decisions):
            return reply
        assert len(paths) == 2
        traces = []
        plans = []
        for mask, car, observation, speed, plan, value in paths:
            assert observation is obs
            samples = projected_path(agent, mask, car, obs, speed, plan)
            clear = (samples + "E").index("E")
            assert "B" not in samples
            assert value == (clear if old else (clear, "EE" in samples))
            traces.append(samples)
            plans.append(list(plan))
        ordinary, wider = traces
        escape = "EE" in ordinary and set(wider) == {"."}
        picture = sha256(obs.image).hexdigest()
        if old:
            row = prior[obs.frame]
            assert picture == row["picture"] and plans == [
                row[k]["plan"] for k in ("ordinary", "wider")
            ]
            scores = [row[k]["scored"] for k in ("ordinary", "wider")]
            use = row["used_wider"]
            assert use == (scores[1] >= scores[0])
        else:
            ((use, scores, features),) = decisions
            assert features == ("EE" in ordinary, (wider + "E").index("E"))
            assert use == (escape or scores[1] >= scores[0])
        keys = ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])
        assert reply.tool == "sequence" and reply.params == {
            "steps": agent.race_key_steps(keys[d] for d in plans[int(use)])
        }
        events.append(
            dict(
                frame=obs.frame,
                picture=picture,
                ordinary=ordinary,
                wider=wider,
                scored_ticks=scores,
                used_wider=use,
                clear_at_a_cost=escape and scores[1] < scores[0],
            )
        )
        return reply

    from contextlib import ExitStack

    with ExitStack() as patches:
        patches.enter_context(patch.object(agent, function, side))
        patches.enter_context(patch.object(agent.Agent, "step", step))
        if not old:
            patches.enter_context(
                patch.object(agent, "keep_wider_racing_turn", compare)
            )
        replay = inspect(folder, "trial", replay_only=True, builds=builds)
    assert replay["matches"] == len(replay["choices"])
    assert not old or len(events) == len(prior)
    return dict(decisions=replay["matches"], events=events)


def measure(root, players, historical=False):
    study = HERE.parent / "preserve-stripe-ticks" if historical else HERE
    builds = read(study / "builds.json")
    sys.path[:0] = [str(players / "trial"), str(players / "kit")]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["trial"]["agent"]
    )
    earlier = read(study / "stripe-decisions.json") if historical else {}
    repeats = read(study / "repeats.json") if (study / "repeats.json").exists() else {}
    result = {}
    for group, roads in read(study / "courses.json").items():
        for name in roads:
            batch = group + "-repeat" if name in repeats.get(group, []) else group
            folder = root / batch / name / (name + "-trial")
            assert (
                read(folder / "practice.json")["notebook_sha256"]
                == builds["trial"]["notebook"]
            )
            previous = earlier[name]["comparisons"] if historical else None
            result[name] = race_events(folder, builds, agent, previous)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recordings", type=Path)
    p.add_argument("players", type=Path)
    p.add_argument("--historical", action="store_true")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    result = measure(args.recordings.resolve(), args.players.resolve(), args.historical)
    output = HERE / (
        "earlier-contacts.json" if args.historical else "native-contacts.json"
    )
    if args.check:
        assert result == read(output)
    else:
        save(output, result)
    cases = [
        (name, event)
        for name, row in result.items()
        for event in row["events"]
        if event["clear_at_a_cost"]
    ]
    print(
        len(cases),
        "sustained clearances costing points on",
        len({n for n, _ in cases}),
        "roads and",
        len({e["picture"] for _, e in cases}),
        "distinct pictures",
    )
