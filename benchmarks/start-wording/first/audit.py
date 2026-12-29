"""Replay the published board and aim cameras, changing only the start clause."""

from argparse import ArgumentParser
from collections import Counter
from contextlib import chdir
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import platform
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory


PARENT = "d9a1ba85f19499150a1523cfe05c57cbad0404776547bbae0c46b8d26fa991d8"
BLIND = "4e9c8fa36d2a4b11084f5395a0cec2a5c82cf6b895985501845e71e318bf80ef"
CELLS = "submission-output/compact-policy-sources/notebook_imports.py"
RECEIPTS = "notebook-receipts/replay.py"
NATIVE = "disc-captures/proof.py"
CAMERA = "unfamiliar-paddle/camera_replay.py"
SOURCES = {
    CELLS: "bad891f84a8d1cefef1fa8b272dddc952ea4c70feec6ae5f7c219f2afa7710c7",
    RECEIPTS: "68f60c7ce9a437c2d1e52ed19d855fcaa0f18a4bdfe6fa375ebaa9a4212d127b",
    NATIVE: "091df0a640430ff56885922a2030b606102ba4e2c74e6b7974c0411b382b7e25",
    CAMERA: "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb",
    "board-buttons/freeze.json": "d9543daa0e7243b388244a2ac7d30836560211469234be2d1f541314320e1b42",
    "board-buttons/cameras.tar.xz": "11d5f7a13094a10be53a41c57e8a079d4adaf10de4a37f06540471a876c3c226",
    "clear-shots/freeze.json": "f971f83e3508350d755d6a70d4eaf5e4cec5c9525ab223a84508e5e7c0a04947",
    "clear-shots/cameras.tar.xz": "86a721a46f06c7745a5f2f554566708dc1ff780db6f02192acaa31eefe5beea2",
}
SDK = {
    "gga/protocol.py": "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6",
    "kaggle_evaluation/core/relay.py": "e86bc7173bb89abc74b927a4c1f81ecc0e13ad2768569ac6ef67eeeafca30358",
}
WORDING = {
    "original": None,
    "by": "Start by clicking {label}.",
    "purpose_first": "To begin, click the {label} button.",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def requests(folder, plan, case, camera_turns):
    """Check the unedited organizer wire bytes and receipts against the recorded actions."""
    from kaggle_evaluation.core.relay import Client

    practice = json.loads((folder / "practice.json").read_bytes())
    count = case["seconds"] * 5 - 1
    assert practice["notebook_sha256"] == plan["notebooks"]["trial"]
    assert practice["seed"] == case["seed"] and practice["game"] == case["game"]
    assert practice["steps"] == count and practice["game_s"] == case["seconds"]
    assert not any(practice[k] for k in ("agent_errors", "dropped", "refused"))
    stream = camera_turns(folder, count, partial(Client.serialize_request, None))
    turns = []
    for step, (row, ctx, packet, tools, _) in enumerate(stream, 1):
        frame = step * 4
        info = packet["info"]
        assert packet["frame"] == frame and packet["elapsed_s"] == frame / 20
        assert [t for t, _ in packet["frames"]] == [n / 20 for n in range(frame - 3, frame + 1)]
        assert packet["image"] == packet["frames"][-1][1]
        assert [info["width"], info["height"]] == case["viewport"]
        assert all(info[key] == case[key] for key in ("controls", "description"))
        ack = packet["last_action"]
        if turns:
            assert ack["tool"] == turns[-1][0]["tool"] and ack["ok"] is True
            assert frame - 4 < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == frame
            assert not any(ack.get(k) for k in ("error", "notice", "dropped", "replaced"))
        else:
            assert not ack and row["tool"] == "click" and row["params"].get("button", "left") == "left"
        expected = dict(tool=row["tool"], params=row["params"])
        turns.append((expected, ctx["wire_sha256"], packet, tools))
    assert len(turns) == count
    return turns


def archives(benchmarks, root):
    camera_turns = run_path(str(benchmarks / CAMERA))["camera_turns"]
    games = {}
    evidence = {}
    for source in ("board-buttons", "clear-shots"):
        plan = json.loads((benchmarks / source / "freeze.json").read_bytes())
        with tarfile.open(benchmarks / source / "cameras.tar.xz") as archive:
            archive.extractall(root / source, filter="data")
        for name, case in plan["cases"].items():
            folder = root / source / "pairs" / (name + "-trial")
            if source == "clear-shots":
                folder /= "game"
            turns = requests(folder, plan, case, camera_turns)
            games[name] = case["label"], turns
            ordered = b"".join(bytes.fromhex(turn[1]) for turn in turns)
            evidence[name] = dict(archive=source, recorded_notebook=plan["notebooks"]["trial"],
                                  verified_requests=len(turns), verified_pictures=4 * len(turns),
                                  receipts=len(turns) - 1, ordered_requests=sha256(ordered).hexdigest(),
                                  first_request=turns[0][1], first_jpeg=sha256(turns[0][2]["image"]).hexdigest())
    assert set(games) == {"walk", "columns", "field", "discs", "word", "icon"}
    return games, evidence


def decide(player, packet, catalog, clause):
    from gga.protocol import Observation, ToolSpec, validate

    obs = Observation(**deepcopy(packet))
    info = obs.info
    if clause is not None:
        original, rest = info["controls"].split(". ", 1)
        assert original in ("Click Play to start", "Click Start to begin")
        info["controls"] = clause + " " + rest
    tools = [ToolSpec(**spec) for spec in deepcopy(catalog)]
    reply = player.step(obs, tools)
    params = validate(reply.tool, reply.params, info["width"], info["height"])
    return dict(tool=reply.tool, params=params)


def replay(turns, clause):
    from agent import Agent

    player = Agent()
    actions = Counter()
    differences = []
    conditioned_calls = conditioned_matches = 0
    for expected, wire, packet, catalog in turns:
        actual = decide(player, packet, catalog, clause)
        actions[actual["tool"]] += 1
        if packet["frame"] == 4:
            first = actual
        # Once a reply changes, later pictures and acknowledgments still belong
        # to the recorded player. Keep these comparisons as diagnostics only.
        conditioned = bool(differences)
        if conditioned:
            conditioned_calls += 1
            conditioned_matches += actual == expected
        if actual != expected:
            differences.append(dict(frame=packet["frame"], request=wire, conditioned=conditioned,
                                    expected=expected, actual=actual))
    original = turns[0][2]["info"]["controls"].split(". ", 1)[0] + "."
    return dict(clause=clause or original, expected_first=turns[0][0], first=first,
                calls=len(turns), matching_actions=len(turns) - len(differences),
                matching_prefix=len(turns) - conditioned_calls - int(bool(differences)),
                conditioned_calls=conditioned_calls, conditioned_matches=conditioned_matches,
                tools=actions, differences=differences)


def compare(games, template):
    results = {}
    for name, (label, turns) in games.items():
        if template and name == "icon":
            continue
        clause = template.format(label=label) if template else None
        results[name] = replay(turns, clause)
    counts = ("calls", "matching_actions", "matching_prefix", "conditioned_calls", "conditioned_matches")
    totals = {key: sum(game[key] for game in results.values()) for key in counts}
    assert totals["calls"] == (645 if template else 794)
    launches = sum(game["first"] == game["expected_first"] for game in results.values())
    return dict(games=results, matching_launches=launches, **totals)


def blind_score(path, opening):
    from agent import Agent

    data = path.read_bytes()
    if sha256(data).hexdigest() != BLIND:
        raise ValueError("Different independent instruction set")
    groups = json.loads(data)
    assert set(groups) == {"positive", "negative"}
    assert all(isinstance(group, list) and len(group) == 24 for group in groups.values())
    assert len({s.strip() for group in groups.values() for s in group if isinstance(s, str) and s.strip()}) == 48
    launch, wire, packet, catalog = opening
    assert packet["frame"] == 4 and packet["info"]["controls"].startswith("Click Play to start. ")
    rows = []
    counts = {"positive": 0, "negative": 0}
    for kind, instructions in groups.items():
        expected = launch if kind == "positive" else dict(tool="skip", params={})
        for clause in instructions:
            actual = decide(Agent(), packet, catalog, clause)
            counts[kind] += actual == expected
            rows.append(dict(kind=kind, clause=clause, actual=actual, expected=expected, correct=actual == expected))
    return dict(sha256=BLIND, source_request=wire, cases=rows, **counts,
                passed=counts["positive"] >= 18 and counts["negative"] == 24)


def audit(args, root):
    for base, sources in ((args.benchmarks, SOURCES), (args.kit, SDK)):
        for name, pin in sources.items():
            if digest(base / name) != pin:
                raise ValueError("Different replay source: " + name)
    book = args.build / "sdcp-contest.ipynb" if args.build.is_dir() else args.build
    cells = ["".join(c["source"]) for c in json.loads(book.read_bytes())["cells"] if c["cell_type"] == "code"]
    receipts = run_path(str(args.benchmarks / RECEIPTS))
    stage = root / "player"
    stage.mkdir()
    modules = receipts["restore"](book, args.benchmarks / CELLS, stage)
    sys.path[:0] = [str(stage), str(args.kit)]
    from gga import protocol

    assert protocol.API_VERSION == "1.3"
    games, evidence = archives(args.benchmarks, root)
    with chdir(stage):
        native = run_path(str(args.benchmarks / NATIVE))["compile_helpers"](cells[-2])
        assert len(native) == 8
        variants = {name: compare(games, template) for name, template in WORDING.items()}
        blind = blind_score(args.blind, games["walk"][1][0]) if args.blind else None
        loaded = receipts["loaded_files"](stage, modules, args.kit)
    originals = variants["original"]
    preserved = originals["matching_actions"] == originals["calls"]
    passed = all(v["matching_actions"] == v["calls"] for v in variants.values())
    if blind is not None:
        passed = passed and blind["passed"]
    return dict(notebook=digest(book), code_sha256=sha256(json.dumps(cells).encode()).hexdigest(),
                python=platform.python_version(), api=protocol.API_VERSION, sdk=SDK, sources=SOURCES,
                modules=modules, loaded=sorted(loaded), native=native, evidence=evidence,
                variants=variants, blind=blind, preserved=preserved, passed=passed)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("build", "kit", "benchmarks", "output"):
        cli.add_argument(field, type=Path)
    cli.add_argument("--blind", type=Path, help="Score the frozen 48 instructions on the walk opening")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run python -I -B with assertions enabled")
    for field, path in vars(args).items():
        if isinstance(path, Path):
            setattr(args, field, path.resolve())
    if args.output.exists():
        cli.error("Choose a fresh output file")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as folder:
        report = audit(args, Path(folder))
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    for name, result in report["variants"].items():
        print(name, result["matching_launches"], "launches,", result["matching_actions"], "of",
              result["calls"], "matched,", result["conditioned_calls"], "conditioned")
    if report["blind"]:
        print("blind", report["blind"]["positive"], "positive,", report["blind"]["negative"], "negative")
    baseline = report["notebook"] == PARENT and report["preserved"]
    raise SystemExit(0 if baseline or report["passed"] else 1)
