"""Cross a fixed set of launch instructions with verified first observations."""
from argparse import ArgumentParser
from contextlib import chdir, closing
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns


SCREENS = ("visible", "recovery", "bindings", "launch")
FAMILIES = ("runner", "drag", "aim", "columns", "discs", "field")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def first_packet(series, name, card, camera, serialize):
    """Extract just the verified indexes and the first four photographs."""
    prefix = f"pairs/{name}-trial/"
    indices = ("turns.jsonl", "camera-requests.jsonl", "pictures.json")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "pictures").mkdir()
        needed = set(indices)
        with tarfile.open(series / "cameras" / (name + ".tar.xz"), "r|xz") as archive:
            for member in archive:
                if not member.name.startswith(prefix):
                    continue
                relative = member.name.removeprefix(prefix)
                if relative not in needed:
                    continue
                assert member.isfile()
                data = archive.extractfile(member).read()
                if relative in indices:
                    assert sha256(data).hexdigest() == card["evidence"][relative]
                if relative == "pictures.json":
                    recent = json.loads(data)[0]["recent"]
                    assert [seconds for seconds, _ in recent] == [tick / 20 for tick in range(1, 5)]
                    for _, key in recent:
                        assert len(bytes.fromhex(key)) == 32
                        needed.add(f"pictures/{key}.jpg")
                (root / relative).write_bytes(data)
                needed.remove(relative)
                if not needed:
                    break
        assert not needed
        with closing(camera(root, 149, serialize)) as stream:
            _, context, obs, tools, _ = next(stream)
        assert obs["frame"] == 4 and not obs["last_action"] and not obs["history"]
        return context["wire_sha256"], obs, tools


def measure(packet, brief, launch, on_symbol, serialize):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec, validate

    wire, source, tools = packet
    request = deepcopy(source)
    if brief is not None:
        assert set(brief) == {"controls", "description"}
        request["info"].update(brief)
    modified = serialize("predict", {"observation": request, "tools": tools})
    signature = sha256(modified.SerializeToString(deterministic=True)).hexdigest()
    if brief is None:
        assert signature == wire
    obs = Observation(**request)
    catalog = [ToolSpec(**item) for item in tools]
    player = Agent()
    start = perf_counter_ns()
    reply = player.step(obs, catalog)
    duration = perf_counter_ns() - start
    assert duration < 200_000_000
    params = validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])
    _, expected, target = launch
    matched = reply.tool == expected
    if matched and expected == "click":
        matched = params.get("button", "left") == "left" and on_symbol(obs.image, target, params)
    elif matched:
        matched = params["key"] == target["key"] and params.get("hold_ms", 100) == target["hold_ms"]
    return dict(request=signature, tool=reply.tool, params=params, launch=matched)


def evaluate(benchmarks, kit, book, prompts):
    root = benchmarks / "round-entry"
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    cells = benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    scratch = Path.cwd()
    modules = receipts["restore"](book, cells, scratch)
    sys.path[:0] = [str(scratch), str(kit)]
    code = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    assert len(run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])) == 8
    from kaggle_evaluation.core.relay import Client
    serialize = partial(Client.serialize_request, None)
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    scoring = root / "independent/scoring.py"
    on_symbol = run_path(str(scoring))["on_symbol"]
    totals = dict(original=0, positive=0, adverse_inputs=0)
    series = {}
    for folder in SCREENS:
        archive = root / folder / "fresh"
        plan = read(archive / "registration.json")
        results = read(archive / "results.json")
        pin = read(root / folder / "summary.json")["independent"]["registration"]
        assert pin == digest(archive / "registration.json") == results["registration"]
        for source, signatures in ((kit, plan["sdk"]), (benchmarks, plan["readers"])):
            assert all(digest(source / file) == sha for file, sha in signatures.items())
        assert plan["files"]["scoring.py"] == digest(scoring)
        assert set(plan["cases"]) == set(FAMILIES)
        cases = {}
        for name in FAMILIES:
            case = plan["cases"][name]
            card = results["games"][name]["players"]["trial"]
            packet = first_packet(archive, name, card, camera, serialize)
            assert all(packet[1]["info"][key] == case["registry"][key] for key in ("description", "controls"))
            source = prompts / (name + ".json")
            brief = read(source)
            assert set(brief) == {"positive", "adverse"} and all(len(group) == 4 for group in brief.values())
            original = measure(packet, None, case["proof"][0], on_symbol, serialize)
            totals["original"] += original["launch"]
            groups = {}
            for group, items in brief.items():
                groups[group] = [measure(packet, item, case["proof"][0], on_symbol, serialize) for item in items]
            totals["positive"] += sum(item["launch"] for item in groups["positive"])
            totals["adverse_inputs"] += sum(item["tool"] != "skip" for item in groups["adverse"])
            cases[name] = dict(source=digest(source), original=original, **groups)
        series[folder] = dict(registration=pin, cases=cases)
    receipts["loaded_files"](scratch, modules, kit)
    return dict(notebook=digest(book), measurement=digest(Path(__file__).resolve()), totals=totals, series=series)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "book", "prompts", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        result = evaluate(args.benchmarks, args.kit, args.book, args.prompts)
    with args.output.open("x") as target:
        print(json.dumps(result, indent=2), file=target)
    print(result["totals"])
