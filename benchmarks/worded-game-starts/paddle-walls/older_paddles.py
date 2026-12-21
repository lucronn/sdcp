"""Replay the previous three paddle games through both frozen contestants."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from types import ModuleType

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / "unfamiliar-paddle"
CASES = {
    "keyboard_breakout": OLD / "games/short-a.tar.xz",
    "keyboard_pong": OLD / "games/short-b.tar.xz",
    "mouse_breakout": OLD / "pointer/acknowledged/trial-mouse.tar.xz",
}


def module(notebook, identity, role, runtime):
    raw = notebook.read_bytes()
    assert sha256(raw).hexdigest() == identity[role]
    cells = {c["id"]: c["source"] for c in json.loads(raw)["cells"]}
    assert "".join(cells["agent"][1:]).encode() == (runtime / "agent.py").read_bytes()
    source = "".join(cells["paddle"][1:]).encode()
    assert sha256(source).hexdigest() == identity[role + "_paddle"]
    result = ModuleType("paddle_" + role)
    sys.modules[result.__name__] = result
    exec(compile(source, "paddle.py", "exec"), result.__dict__)
    return result


def compare(path, players):
    from agent import Agent
    from gga.protocol import Observation, tools

    with tarfile.open(path) as archive:
        files = {f.name: archive.extractfile(f).read() for f in archive if f.isfile()}
    packets = json.loads(files["pictures.json"])
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    practice = json.loads(files["practice.json"])
    info = packets[0]["info"]
    catalog = tools(info["width"], info["height"])
    observations = []
    for packet, row in zip(packets, turns, strict=True):
        frames = []
        for t, key in packet["recent"]:
            data = files["pictures/" + key + ".jpg"]
            assert sha256(data).hexdigest() == key
            frames.append((t, data))
        assert (
            packet["frame"] == row["frame"]
            and packet["image"] == row["image_sha256"] == packet["recent"][-1][1]
        )
        observations.append(
            Observation(
                image=frames[-1][1],
                frames=frames,
                elapsed_s=packet["seconds"],
                frame=packet["frame"],
                held=packet["held"],
                last_action=row["previous"],
                info=dict(
                    info, remaining_s=round(practice["game_s"] - packet["seconds"], 5)
                ),
            )
        )
    actions = {}
    for role, policy in players.items():
        sys.modules["paddle"] = policy
        agent = Agent()
        outputs = [agent.step(obs, catalog) for obs in observations]
        assert isinstance(agent.unfamiliar.paddle, policy.PaddlePlayer)
        actions[role] = [(ans.tool, ans.params) for ans in outputs]
    reference = [(row["tool"], row["params"]) for row in turns]
    differences = [
        p["frame"]
        for p, a, b in zip(
            packets, actions["parent"], actions["candidate"], strict=True
        )
        if a != b
    ]
    return dict(
        decisions=len(turns),
        changed_frames=differences,
        parent_matches_recorded=sum(
            a == b for a, b in zip(reference, actions["parent"], strict=True)
        ),
        source_sha256=sha256(path.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("runtime", "organizer", "parent", "candidate"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--study", type=Path, default=HERE)
    args = cli.parse_args()
    sys.path[:0] = [str(args.runtime.resolve()), str(args.organizer.resolve())]
    identity = json.loads((args.study / "identity.json").read_bytes())
    players = {
        role: module(getattr(args, role), identity, role, args.runtime)
        for role in ("parent", "candidate")
    }
    print(
        json.dumps(
            {name: compare(path, players) for name, path in CASES.items()}, indent=2
        )
    )
