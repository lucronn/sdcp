"""Replay the registered ring opening. Stop on the first action that changes the future."""
from argparse import ArgumentParser
from contextlib import chdir
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def first_move(packet, description):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate

    fields, tools, _ = packet
    obs = Observation(**deepcopy(fields))
    obs.info["description"] = description
    action = Agent().step(obs, [ToolSpec(**tool) for tool in tools])
    params = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
    return [action.tool, params]


def test(benchmarks, kit, opening, notebook, prompts):
    transfer = run_path(str(benchmarks / "rewritten-objectives/transfer.py"))
    replay = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    source = transfer["read"](notebook)
    code = ["".join(c["source"]) for c in source["cells"] if c["cell_type"] == "code"]
    stage = Path.cwd()
    modules = replay["restore"](notebook, benchmarks / transfer["CELL_READER"], stage)
    sys.path[:0] = [str(stage), str(kit)]
    native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(modules) == 34 and len(native) == 8
    reader = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    assert digest(opening / "camera-requests.jsonl") == "cccaaefbbe8a5353cf5d813f331d1a02c459cd0ebdbe4b10179ab7f4aa3ee8fa"
    packets, wire, moves = transfer["recorded"]("ring", opening, reader)
    info = packets[0][0]["info"]
    original = info["description"]
    reference, _ = transfer["evaluate"](packets, original)
    assert reference == {"matched": True, "decisions": 40}
    from ring_stack import ring_task

    data = transfer["read"](prompts)
    positive, negative = data["equivalent"], data["incompatible"]
    assert len(positive) in {8, 24} and len(negative) == 24
    assert all(isinstance(p, str) and p.strip() for p in positive + negative)
    assert len(set(positive + negative + [original])) == len(positive) + len(negative) + 1
    results = [transfer["evaluate"](packets, text)[0] for text in positive]
    contrary = []
    for text in negative:
        selected = ring_task(info["controls"].lower(), text.lower())
        actual = first_move(packets[0], text)
        contrary.append(dict(selected=selected, first_move=actual, rejected=not selected and actual == ["skip", {}]))
    loaded = replay["loaded_files"](stage, modules, kit)
    assert {"agent.py", "ring_stack.py"} <= loaded.keys()
    return dict(notebook=digest(notebook), cells=sha256(json.dumps(code).encode()).hexdigest(),
                prompts=digest(prompts), requests=wire, reference=reference, original_moves=moves,
                reader=modules["ring_stack.py"], loaded=sorted(loaded), helpers=sorted(native),
                matches=sum(item["matched"] for item in results), equivalent=results,
                rejected=sum(item["rejected"] for item in contrary), incompatible=contrary)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "opening", "notebook", "prompts", "output"):
        parser.add_argument(field, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        parser.error("Run with -I -B and assertions enabled")
    with TemporaryDirectory() as folder, chdir(folder):
        report = test(args.benchmarks, args.kit, args.opening, args.notebook, args.prompts)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(report["matches"], "equivalent,", report["rejected"], "rejected")
