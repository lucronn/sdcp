"""Check whether a full-width header masks the first move on a smaller grid."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json
import sys


def replay(restrict):
    player = agent.Agent()
    actions = []
    original = minefield.fences

    def detect(gray, axis):
        lines = original(gray, axis)
        if axis == 0 and not lines:
            bounds = original(gray, 1)
            if bounds:
                return original(gray[:, bounds[0]:bounds[-1]], axis)
        return lines

    try:
        if restrict:
            minefield.fences = detect
        for row in turns:
            obs = packet("field", row["frame"], "trial")
            assert sha256(obs.image).hexdigest() == row["image_sha256"]
            answer = player.step(obs, tools(obs.info["width"], obs.info["height"]))
            actions.append(dict(frame=obs.frame, tool=answer.tool, params=answer.params))
            if (answer.tool, answer.params) != (row["tool"], row["params"]):
                assert restrict and obs.frame == 16
                break
    finally:
        minefield.fences = original
    return actions


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import minefield
    from gga.protocol import Observation, tools

    expected = json.loads((args.modules.parent / "build.json").read_bytes())
    for name, digest in expected["files"].items():
        assert sha256((args.modules / name).read_bytes()).hexdigest() == digest
    score = json.loads((args.lab / "results.json").read_bytes())["games"]["field"]["players"]["trial"]
    assert score["notebook"] == expected["notebook"]
    folder = args.lab / "pairs/field-trial"
    for name in ("pictures.json", "turns.jsonl", "camera-requests.jsonl"):
        assert sha256((folder / name).read_bytes()).hexdigest() == score["evidence"][name]
    turns = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()[:4]]
    packet = run_path(str(Path(__file__).with_name("test_board.py")),
                      init_globals=dict(args=args, Observation=Observation))["packet"]
    baseline = replay(False)
    restricted = replay(True)
    assert baseline[-1]["tool"] == "skip"
    assert restricted[-1] == dict(tool="click", frame=16, params=dict(x=41, y=73))
    print(json.dumps(dict(notebook=expected["notebook"], baseline=baseline, restricted=restricted), indent=2))
