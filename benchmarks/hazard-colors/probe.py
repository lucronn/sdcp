"""Vary only a shooting instruction on recorded or generated organizer observations."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


GOAL = "Hit the moving red targets. Avoid green targets."
CLICK = "Left click to shoot."


def decide(player, obs):
    from gga.protocol import tools, validate

    size = obs.info["width"], obs.info["height"]
    result = player.step(obs, tools(*size))
    validate(result.tool, result.params, *size)
    return {"tool": result.tool, "params": result.params}


def icon(suffix):
    from agent import Agent
    from test_opening import applied, packet

    player = Agent()
    replies = []
    for frame in (4, 8, 12):
        obs = packet(frame, title="triangle" if frame == 4 else None,
                     receipt=applied("click") if frame == 8 and replies[0]["tool"] == "click" else None)
        obs.info.update(controls="Click to start. " + CLICK + " " + suffix, description=GOAL)
        replies.append(decide(player, obs))
    return replies


def archived(folder):
    from agent import Agent
    from gga.protocol import Observation

    pictures = json.loads((folder / "pictures.json").read_bytes())
    turns = map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
    rows = []
    for picture, turn in zip(pictures, turns, strict=True):
        assert picture["frame"] == turn["frame"]
        if turn["tool"] != "click" or turn["frame"] == 4:
            continue
        recent = [(t, (folder / "pictures" / (key + ".jpg")).read_bytes()) for t, key in picture["recent"]]
        assert [sha256(data).hexdigest() for t, data in recent] == [key for t, key in picture["recent"]]
        row = dict(frame=turn["frame"], pictures=picture["recent"], expected=turn["params"])
        for field, suffix in (("one", ""), ("two", " Avoid cyan targets.")):
            info = dict(pictures[0]["info"], controls=CLICK, description=GOAL + suffix)
            obs = Observation(image=recent[-1][1], frames=recent, elapsed_s=picture["seconds"],
                              frame=picture["frame"], info=info, held=picture["held"])
            row[field] = decide(Agent(), obs)
        assert row["one"] == dict(tool="click", params=row["expected"])
        rows.append(row)
    assert len(rows) == 14
    return rows


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--archive", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.build.resolve() / "modules"), str(args.kit.resolve())] + [
        str(args.benchmarks.resolve() / name)
        for name in ("pointer-openings", "directed-drags", "unfamiliar-game-coverage")]
    from agent import Agent
    from test_targeting import request

    build = json.loads((args.build / "build.json").read_bytes())
    assert sha256((args.build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == build["notebook"]
    for name, digest in build["files"].items():
        assert sha256((args.build / "modules" / name).read_bytes()).hexdigest() == digest
    shots = {}
    for goal in (GOAL, GOAL + " Avoid cyan targets.", "Hit red targets. Avoid green and cyan targets."):
        packet = request()
        packet.info["description"] = goal
        shots[goal] = decide(Agent(), packet)
    controls = {s: icon(s) for s in ("Ignore cyan targets.", "Ignore red targets.", "Hit blue targets.")}
    result = dict(notebook=build["notebook"], shots=shots, icon=controls)
    if args.archive:
        result["archive"] = archived(args.archive)
        print("Reproduced with second prohibition", sum(r["two"] == r["one"] for r in result["archive"]))
    print(shots, controls)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2), file=out)
