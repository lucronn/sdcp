"""Replay runner instructions up to the first action that differs from the scoring run."""
from argparse import ArgumentParser
from contextlib import chdir
from copy import deepcopy
from functools import partial
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


ROUNDS = (".", "followup", "transfer", "meaning", "confidence", "scope", "roles", "readout",
          "visible", "recovery", "bindings", "launch")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def prefix(benchmarks, lab):
    from kaggle_evaluation.core.relay import Client

    prior = benchmarks / "round-entry/launch/fresh"
    summary = read(prior.parent / "summary.json")
    registration = summary["independent"]["registration"]
    assert registration == digest(prior / "registration.json") == digest(lab / "registration.json")
    plan = read(lab / "registration.json")
    grade = read(prior / "results.json")
    assert grade["registration"] == registration
    run = grade["games"]["runner"]["players"]["trial"]
    assert run["notebook"] == summary["notebook"] == plan["books"]["trial"]
    source = lab / "pairs/runner-trial"
    assert all(digest(source / name) == pin for name, pin in run["evidence"].items())
    reader = "unfamiliar-paddle/camera_replay.py"
    assert digest(benchmarks / reader) == plan["readers"][reader]
    assert digest(lab / "scoring.py") == plan["files"]["scoring.py"]
    camera = run_path(str(benchmarks / reader))["camera_turns"]
    scoring = run_path(str(lab / "scoring.py"))
    referee = scoring["Round"](plan["cases"]["runner"])
    event = run["events"][0]
    assert event["tool"] == "sequence" and event["frame"] == run["first_point_frame"]
    serialize = partial(Client.serialize_request, None)
    packets = []
    previous = None
    stream = camera(source, 149, serialize)
    try:
        for row, context, obs, catalog, _ in islice(stream, (event["frame"] + 3) // 4):
            for seconds, picture in obs["frames"]:
                tick = round(seconds * 20)
                if tick == obs["frame"]:
                    referee.receipt(obs, previous)
                referee.see(tick, *scoring["lamps"](picture, include_entry=True))
            if obs["frame"] >= event["frame"]:
                break
            referee.request(row, obs)
            packets.append((row, obs, catalog))
            previous = row
    finally:
        stream.close()
    assert referee.events == [event] and packets[-1][0]["frame"] >= event["receipt"]
    return packets, event


def replay(packets, prompt):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate

    player = Agent()
    for row, recorded, catalog in packets:
        packet = deepcopy(recorded)
        packet["info"].update(prompt)
        obs = Observation(**packet)
        tools = [ToolSpec(**item) for item in catalog]
        start = perf_counter_ns()
        action = player.step(obs, tools)
        assert perf_counter_ns() - start < 200_000_000
        params = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
        if (action.tool, params) != (row["tool"], row["params"]):
            return dict(divergence=obs.frame, tool=action.tool, params=params)
    return dict(divergence=None)


def measure(benchmarks, kit, book, lab):
    plan = read(lab / "registration.json")
    assert all(digest(kit / path) == pin for path, pin in plan["sdk"].items())
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    cells = benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    root = Path.cwd()
    modules = receipts["restore"](book, cells, root)
    sys.path[:0] = [str(root), str(kit)]
    code = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    assert len(run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])) == 8
    packets, event = prefix(benchmarks, lab)
    results = {}
    for name in ROUNDS:
        file = benchmarks / "round-entry" / name / "prompts/runner.json"
        prompts = read(file)["positive"]
        assert len(prompts) == 4 and all(set(p) == {"description", "controls"} for p in prompts)
        results[name] = dict(prompts=digest(file), replies=[replay(packets, p) for p in prompts])
    receipts["loaded_files"](root, modules, kit)
    differences = [r["divergence"] for group in results.values() for r in group["replies"]]
    return dict(notebook=digest(book), registration=digest(lab / "registration.json"),
                event=event, turns=len(packets), cases=len(differences),
                starts=sum(frame != 4 for frame in differences),
                exact=differences.count(None), rounds=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "book", "lab", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        result = measure(args.benchmarks, args.kit, args.book, args.lab)
    with args.output.open("x") as stream:
        print(json.dumps(result, indent=2), file=stream)
    print(result["cases"], result["starts"], result["exact"])
