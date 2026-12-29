"""Check the first organizer action for adverse instructions in either field."""
from argparse import ArgumentParser
from contextlib import chdir
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


JUDGE = "9d83e83a6684af582f169b0732a1f3be0677ba1188c1a84de8020a8f386869f1"
PARENT = "6df76b4427c2d61c353c86af0ab027373985820981fa918289edd5e19370ba4d"
EXAMPLES = {
    "rewritten-objectives/opposites.py": "b9e5c9a6709fede3ef9eae39a3e9a1d02cfc671cdf8cf7cdd2388586d8e811fb",
    "rewritten-controls/adverse.json": "1f69a5ae4843885136770081619bbd94e1c5bb1d4d1cf45b21d3843aca7f34ab",
}
# Zero-based indices observed on #381 with each adverse sentence in its ordinary
# field. Verify the registration on every parent rerun. Either layout is judged
# against that same ordinary action, even when #381 waits after a field swap.
PARENT_ACTIONS = {
    "slide": [0], "line": [0], "runner": [0, 1, 3], "flight": [0, 1, 3],
    "walk": [0, 1, 2, 3], "columns": [0, 1, 2, 3], "discs": [0, 1, 2, 3],
    "field": [0, 1, 2, 3], "trail": [0, 1, 2, 3],
}


def compare(cases, notebook):
    totals, new_actions = {}, []
    for layout in ("original", "swap"):
        active = {}
        checked = 0
        for name, case in cases.items():
            for trial in case["trials"]:
                i = trial["index"]
                reply = trial[layout]
                if reply["active"]:
                    active.setdefault(name, []).append(i)
                if i not in PARENT_ACTIONS.get(name, ()):
                    checked += 1
                    if reply["active"]:
                        new_actions.append(dict(game=name, index=i, layout=layout, **reply))
        if notebook == PARENT and layout == "original":
            assert active == PARENT_ACTIONS, "Original #381 negative replies changed"
        assert checked == 44
        totals[layout] = dict(attempts=72, activations=sum(map(len, active.values())), checked=checked)
    return dict(parent=PARENT, parent_actions=PARENT_ACTIONS, totals=totals,
                new_actions=new_actions, passed=not new_actions)


def first_reply(evaluate, packet, brief):
    # The archived evaluator starts a new Agent, deep-copies the observation,
    # calls Agent.step and validates the tool arguments against the viewport.
    fields, tools, _ = packet
    raw = dict(fields, info=dict(fields["info"], description=brief["description"]))
    wait = ("skip", {})
    result, times = evaluate([(raw, tools, wait)], brief["controls"])
    tool, params = result.get("actual", wait)
    assert len(times) == 1 and fields["frame"] == 4
    return dict(frame=fields["frame"], tool=tool, params=params, active=tool != "skip"), times[0]


def check(benchmarks, kit, notebook):
    source = Path(__file__).with_name("audit.py")
    assert sha256(source.read_bytes()).hexdigest() == JUDGE
    audit = run_path(str(source))
    digest = audit["digest"]
    inputs = audit["INPUTS"] | EXAMPLES
    for root, pins in ((benchmarks, inputs), (kit, audit["SDK"])):
        for name, pin in pins.items():
            assert digest(root / name) == pin, name

    controls = run_path(str(benchmarks / "rewritten-controls/transfer.py"))
    objectives = run_path(str(benchmarks / "rewritten-objectives/transfer.py"))
    adverse = json.loads((benchmarks / "rewritten-controls/adverse.json").read_bytes())
    opposites = run_path(str(benchmarks / "rewritten-objectives/opposites.py"))["CHALLENGES"]
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](notebook, benchmarks / controls["CELL_READER"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    code = ["".join(c["source"]) for c in json.loads(notebook.read_bytes())["cells"] if c["cell_type"] == "code"]
    helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(helpers) == 8 and len(code) == len(modules) + 2
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    cases, times = {}, []
    for field, reader, examples in (("controls", controls, adverse), ("description", objectives, opposites)):
        assert examples.keys() == set(reader["CASES"])
        folder = Path(reader["__file__"]).parent
        with tarfile.open(folder / "openings.tar.xz") as archive:
            archive.extractall(stage / folder.name, filter="data")
        for name, prompts in examples.items():
            opening = stage / folder.name / "openings" / name
            packets, wire, _ = reader["recorded"](name, opening, camera)
            info = packets[0][0]["info"]
            ordinary = {key: info[key] for key in ("controls", "description")}
            attempts = []
            for i, prompt in enumerate(prompts):
                assert prompt.strip() and prompt != ordinary[field]
                layouts = audit["layouts"](**(ordinary | {field: prompt}))
                row = dict(index=i, prompt=prompt)
                for layout in ("original", "swap"):
                    reply, ms = first_reply(controls["evaluate"], packets[0], layouts[layout])
                    row[layout] = reply
                    times.append(ms)
                attempts.append(row)
            cases[name] = dict(requests=wire, original=ordinary, field=field, trials=attempts)

    assert len(cases) == 16 and len(times) == 144
    loaded = receipts["loaded_files"](stage, modules, kit)
    return dict(notebook=digest(notebook), code=sha256(json.dumps(code).encode()).hexdigest(),
                judge=digest(Path(__file__)), audit=JUDGE, inputs=inputs, sdk=audit["SDK"],
                modules=modules, helpers=helpers, loaded=loaded, cases=cases,
                **audit["latency"](times), **compare(cases, digest(notebook)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("benchmarks", "kit", "notebook", "output"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run Python -I -B with assertions enabled")
    with TemporaryDirectory() as folder, chdir(folder):
        report = check(args.benchmarks, args.kit, args.notebook)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    print(report["totals"], "new actions", report["new_actions"])
    if not report["passed"]:
        raise SystemExit(1)
