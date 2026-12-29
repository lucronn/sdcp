"""Check a launch followed by a drag against the first eighteen independent sets."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys


SKIP = "skip", {}


def held(first, mid, active):
    active.held["keys"] = ["Space"]


def rejected(first, mid, active):
    mid.last_action["ok"] = False


def matrix(root, packets, instructions, endpoints):
    replay = run_path(str(root / "ground/test_drag.py"),
                      init_globals=dict(packets=packets, agent=agent, tools=tools))
    decide = replay["decide"]
    assert len(instructions) == 18 and len(packets) == 7
    rows = {}
    adverse = [(held, ""), (rejected, ""), (None, " Do not drag until instructed."),
               (None, " Each blue square placed on a red ball wins one point.")]
    for scene in packets:
        expected = endpoints[scene]
        for name, (goal, controls) in instructions.items():
            frame, (tool, params) = decide(scene, goal, controls)
            assert tool in ("skip", "drag")
            if tool == "drag":
                assert frame == 12
                for keys in (("x", "y"), ("x2", "y2")):
                    assert dist([params[k] for k in keys], [expected[k] for k in keys]) <= 2
            for fault, clause in adverse:
                assert decide(scene, goal + clause, controls, fault)[1] == SKIP, (scene, name, clause)
            rows[scene + "/" + name] = dict(frame=frame, tool=tool, params=params)
    return rows


def measure(root):
    helpers = run_path(str(root / "contrast/transfer.py"), init_globals=dict(Observation=Observation))
    instructions, packets, endpoints = {}, {}, {}
    for tag in (*helpers["ROUNDS"], "contrast", "intent", "resolve"):
        folder = root / tag / "fresh"
        plan = (folder / "registration.json").read_bytes()
        results = json.loads((folder / "results.json").read_bytes())
        controls = (folder / "controls.json").read_bytes()
        assert sha256(plan).hexdigest() == results["registration"]
        assert sha256(controls).hexdigest() == json.loads(plan)["controls"]
        data = helpers["load_game"](folder, "drag", json.loads(controls)["observations"], results["games"])
        helpers["delivery"](data, tag, instructions, packets, endpoints)
    rows = matrix(root, packets, instructions, endpoints)
    return dict(matched=sum(r["tool"] == "drag" for r in rows.values()), deliveries=rows,
                adverse=len(rows) * 4)


def compare(old, new):
    assert old["matched"] >= 96 and old["adverse"] == new["adverse"] == 504
    assert old["deliveries"].keys() == new["deliveries"].keys()
    gained = set()
    for name, before in old["deliveries"].items():
        after = new["deliveries"][name]
        if before["tool"] == "drag":
            assert after == before, name
        elif after["tool"] == "drag":
            gained.add(name.split("/")[1])
    assert new["matched"] > old["matched"] and "resolve" in gained
    return sorted(gained)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "root", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    cli.add_argument("--previous", type=Path)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools

    build = json.loads((args.modules.parent / "build.json").read_bytes())
    for name, pin in build["files"].items():
        assert sha256((args.modules / name).read_bytes()).hexdigest() == pin
    report = dict(notebook=build["notebook"], **measure(args.root))
    if args.previous:
        report["gained"] = compare(json.loads(args.previous.read_bytes()), report)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["matched"], report["adverse"])
