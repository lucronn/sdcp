"""Replay the selected player's pictures into the trial until it first chooses a different move."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit import HERE, contents


def first_change(
    runtime, kit, archive, identity=HERE / "identity.json", recorded_notebook=None
):
    files = contents(archive)
    frozen = json.loads(identity.read_bytes())
    old = json.loads(files["served.json"])
    assert (
        old["notebook"] == (recorded_notebook or frozen["parent"])
        and old["agent"] == frozen["agent"]
    )
    assert (
        sha256((runtime / "growing_trail.py").read_bytes()).hexdigest()
        == frozen["module"]
    )
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == frozen["agent"]
    sys.path[:0] = [str(runtime), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools

    records = json.loads(files["pictures.json"])
    rows = list(map(json.loads, files["turns.jsonl"].splitlines()))
    info = records[0]["info"]
    duration = json.loads(files["practice.json"])["game_s"]
    catalog = tools(info["width"], info["height"])
    player = Agent()
    for i, (packet, row) in enumerate(zip(records, rows, strict=True)):
        frames = [(t, files["pictures/" + key + ".jpg"]) for t, key in packet["recent"]]
        obs = Observation(
            image=frames[-1][1],
            elapsed_s=packet["seconds"],
            frame=packet["frame"],
            info=dict(info, remaining_s=round(duration - packet["seconds"], 5)),
            frames=frames,
            held=packet["held"],
            last_action=row["previous"],
        )
        reply = player.step(obs, catalog)
        if (reply.tool, reply.params) == (row["tool"], row["params"]):
            continue
        trail = player.unfamiliar.trail
        return dict(
            prior=len(rows),
            same_decisions_before_change=i,
            frame=obs.frame,
            seconds=obs.elapsed_s,
            previous=dict(tool=row["tool"], params=row["params"]),
            trial=dict(tool=reply.tool, params=reply.params),
            picture=packet["image"],
            head=trail.head,
            heading=trail.heading,
            food=trail.food,
            visible_length=len(trail.body),
            measured_turn_delay_cells=list(trail.timing.samples),
        )
    return dict(prior=len(rows), same_decisions_before_change=len(rows), frame=None)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("runtime", "kit", "archive"):
        p.add_argument(arg, type=lambda v: Path(v).resolve())
    p.add_argument("--identity", type=Path, default=HERE / "identity.json")
    p.add_argument(
        "--recorded-notebook", help="Hash of a separately frozen comparison notebook"
    )
    print(json.dumps(first_change(**vars(p.parse_args())), indent=2))
