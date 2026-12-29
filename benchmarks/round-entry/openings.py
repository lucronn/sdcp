"""Read new prose on the same first four photographs each player saw in practice."""
from argparse import ArgumentParser
from contextlib import chdir
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns


REFEREE = "combined-briefs/audit.py"
AUDIT = "9d83e83a6684af582f169b0732a1f3be0677ba1188c1a84de8020a8f386869f1"
GROUPS = {"controls": ("runner", "drag", "aim"), "objectives": ("columns", "discs", "field")}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def evaluate(first, brief, support):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate

    fields, tools, move = first
    request = deepcopy(fields)
    assert request["frame"] == 4 and not request["last_action"]
    assert move[0] in ("press_key", "click")
    assert set(brief) == {"description", "controls"}
    assert all(isinstance(text, str) and text.strip() for text in brief.values())
    request["info"].update(brief)
    obs = Observation(**request)
    catalog = [ToolSpec(**item) for item in tools]
    player = Agent()
    start = perf_counter_ns()
    action = player.step(obs, catalog)
    latency = (perf_counter_ns() - start) / 1e6
    assert latency < 200
    params = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
    actual = action.tool, params
    expected = move if support else ("skip", {})
    return dict(expected=expected, actual=actual, matched=actual == expected, ms=latency)


def check(benchmarks, kit, book, directory, scratch):
    referee = benchmarks / REFEREE
    assert digest(referee) == AUDIT
    rules = run_path(str(referee))
    for root, paths in ((benchmarks, rules["INPUTS"]), (kit, rules["SDK"])):
        for relative, pin in paths.items():
            assert digest(root / relative) == pin
    replay = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    cell_reader = benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    modules = replay["restore"](book, cell_reader, scratch)
    sys.path[:0] = [str(scratch), str(kit)]
    code = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    helpers = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(helpers) == 8
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    games = {}
    totals = {"positive": 0, "adverse": 0}
    for group, names in GROUPS.items():
        folder = benchmarks / ("rewritten-" + group)
        reader = run_path(str(folder / "transfer.py"))
        with tarfile.open(folder / "openings.tar.xz") as archive:
            archive.extractall(scratch / group, filter="data")
        for family in names:
            source = directory / (family + ".json")
            brief = read(source)
            assert brief.keys() == totals.keys()
            packets, wire, _ = reader["recorded"](family, scratch / group / "openings" / family, camera)
            card = dict(sha256=digest(source), requests=wire)
            seen = set()
            for kind in totals:
                assert len(brief[kind]) == 4
                rows = []
                for case in brief[kind]:
                    key = tuple(" ".join(case[k].lower().split()) for k in ("controls", "description"))
                    assert key not in seen
                    seen.add(key)
                    result = evaluate(packets[0], case, kind == "positive")
                    rows.append(result)
                    totals[kind] += result["matched"]
                card[kind] = rows
                print(family, kind, sum(r["matched"] for r in rows), flush=True)
            games[family] = card
    loaded = replay["loaded_files"](scratch, modules, kit)
    return dict(notebook=digest(book), judge=digest(Path(__file__)), audit=AUDIT, games=games,
                loaded=sorted(loaded), totals=totals, passed=totals["positive"] >= 18 and totals["adverse"] == 24)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "book", "directory", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as folder, chdir(folder):
        data = check(args.benchmarks, args.kit, args.book, args.directory, Path.cwd())
    with args.output.open("x") as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)
    print(data["totals"], data["passed"])
