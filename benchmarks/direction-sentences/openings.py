"""Replay archived organizer decisions with the same movement keys under different punctuation."""

from argparse import ArgumentParser
from contextlib import chdir
from copy import copy
from functools import partial
from hashlib import sha256
from itertools import islice, permutations
import json
from pathlib import Path
from random import Random
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory


DIRECTIONS = ("left", "down", "up", "right")
SEPARATORS = {"semicolon": "; ", "period": ". ", "newline": "\n"}
# Key order follows DIRECTIONS. The last two fields bound the opening and longer replay.
GAMES = {"Walk": ("aswd", 4, 20), "Slide": ("hjkl", 4, 64), "Steer": ("hjkl", 40, 96)}
WIDE = "ccd26e6dcf5cd9de122ca36ffff83a29e7c3a21f82486483e1216fb597c776c5"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def restore(args, stage):
    reader = args.installed / "notebook_imports.py"
    cells = run_path(str(reader))["python_cells"]
    files = {}
    for name, body in cells(json.loads(args.notebook.read_bytes())):
        assert name == Path(name).name and name not in files
        with (stage / name).open("xb") as out:
            out.write(body)
        files[name] = sha256(body).hexdigest()
    helpers = {}
    for path in sorted(args.installed.glob("*_v1.so")):
        copyfile(path, stage / path.name)
        helpers[path.name] = digest(stage / path.name)
    assert len(helpers) == 7 and "agent.py" in files, "Incomplete runtime"
    sys.path[:0] = [str(stage), str(args.kit)]
    from gga import protocol

    assert protocol.API_VERSION == "1.3" and Path(protocol.__file__).resolve() == args.kit / "gga/protocol.py"
    return dict(emitted=files, native_helpers=helpers, reader=digest(reader),
                api=protocol.API_VERSION, protocol=digest(Path(protocol.__file__)))


def recorded_run(folder, benchmarks, limit):
    from gga.protocol import Observation, ToolSpec
    from kaggle_evaluation.core.relay import Client

    reader = benchmarks / "unfamiliar-paddle/camera_replay.py"
    camera_turns = run_path(str(reader))["camera_turns"]
    practice = json.loads((folder / "practice.json").read_bytes())
    stream = camera_turns(folder, practice["steps"], partial(Client.serialize_request, None))
    packets = [(Observation(**fields), row, [ToolSpec(**tool) for tool in tools])
               for row, _, fields, tools, _ in islice(stream, limit)]
    evidence = {name: digest(folder / name) for name in
                ("practice.json", "turns.jsonl", "pictures.json", "camera-requests.jsonl")}
    return packets, dict(reader=digest(reader), evidence=evidence)


def recorded_trail(benchmarks, limit):
    # This earlier public archive predates the wire index. Use its own SDK reconstruction.
    trail = benchmarks / "growing-trail"
    archive = trail / "vacated/trial-wide.tar.xz"
    assert digest(archive) == WIDE
    paths = sys.path.copy()
    try:
        sys.path.insert(0, str(trail / "long-games"))
        from archived_trail_player import contents, gateway_observations
    finally:
        sys.path[:] = paths
    files = contents(archive)
    tools, observations = gateway_observations(files)
    packets = [(obs, row, tools) for obs, row in islice(observations, limit)]
    camera = json.loads(files["pictures.json"])
    for (obs, _, _), shot in zip(packets, camera):
        assert [[t, sha256(jpeg).hexdigest()] for t, jpeg in obs.frames] == shot["recent"]
    return packets, dict(archive=WIDE, reader=digest(trail / "long-games/archived_trail_player.py"))


def camera(args, task, end):
    if task == "Steer":
        packets, evidence = recorded_trail(args.benchmarks, end // 4)
    else:
        folder = args.walk_run if task == "Walk" else args.merge_run
        packets, evidence = recorded_run(folder, args.benchmarks, end // 4)
    assert len(packets) == end // 4
    pictures = {}
    for i, (obs, row, _) in enumerate(packets):
        frame = (i+1)*4
        assert row["frame"] == obs.frame == frame and obs.elapsed_s == frame / 20
        assert (obs.info["fps"], obs.info["grid_frames"]) == (20, 4)
        assert [time for time, _ in obs.frames] == [f/20 for f in range(frame-3, frame+1)]
        assert obs.image == obs.frames[-1][1] and sha256(obs.image).hexdigest() == row["image_sha256"]
        assert obs.last_action == row["previous"] and not row.get("agent_error")
        if i:
            ack = obs.last_action
            assert ack["tool"] == packets[i-1][1]["tool"] and ack["ok"] is True
            assert frame-4 <= ack["run_frame"] <= ack["received_frame"] < ack["frame"] == frame
            assert not any(ack.get(k) for k in ("error", "refused", "notice", "replaced", "dropped"))
        else:
            assert not obs.last_action
        pictures[frame] = row["image_sha256"]
    evidence.update(pictures=pictures, decisions=len(packets), receipts=len(packets)-1,
                    samples=4*len(packets), original_controls=packets[0][0].info["controls"])
    return packets, evidence


def actions(packets, controls):
    from agent import Agent
    from gga.protocol import validate

    player = Agent()
    commands = []
    for original, _, tools in packets:
        obs = copy(original)
        obs.info = dict(original.info, controls=controls)
        reply = player.step(obs, tools)
        params = validate(reply.tool, reply.params, obs.info["width"], obs.info["height"])
        if reply.tool != "skip":
            commands.append(dict(frame=obs.frame, tool=reply.tool, params=params))
    return commands


def assignments(task, rng):
    if rng is None:
        for keys in permutations(GAMES[task][0]):
            yield dict(zip(DIRECTIONS, keys)), DIRECTIONS
        return
    # Exclude every key from the original two sets.
    for _ in range(24):
        mapping = dict(zip(DIRECTIONS, rng.sample("bcefgimnopqrtuvxyz", 4)))
        order = rng.sample(DIRECTIONS, 4)
        yield mapping, order


def legend(task, clauses, separator):
    return task + ": " + separator.join(clauses) + "."


def negatives(task, clauses, separator):
    def brief(*parts):
        return legend(task, parts, separator)

    first, second, third, fourth = clauses
    duplicate = second.replace(second.split()[1], first.split()[1])
    yield "partial", brief(first, second, third)
    yield "duplicate_key", brief(first, duplicate, third, fourth)
    yield "duplicate_direction", brief(first, second, third, fourth.replace(fourth.split()[-1], first.split()[-1]))
    yield "fifth_binding", brief(*clauses, "press 8 to move " + first.split()[-1])
    yield "unrelated", brief(first, second, "Watch the clock", third, fourth)
    yield "changed_scope", brief(first, second, "Move the camera: " + third, fourth)
    yield "negation", brief(first, "do not " + second, third, fourth)
    yield "no_scope", separator.join(clauses) + "."


def evaluate(task, packets, rng, rows):
    phase = "original" if rng is None else "fresh"
    keys, opening, _ = GAMES[task]
    # Read the actual direction plan from the original brief on the same stream.
    original = actions(packets, packets[0][0].info["controls"])
    physical = ["Arrow" + d.title() for d in DIRECTIONS] if task == "Steer" else keys
    directions = dict(zip(physical, DIRECTIONS))
    plan = [(r["frame"], directions[r["params"]["key"]]) for r in original if r["tool"] == "press_key"]
    assert len(plan) == len(original) and plan and plan[0][0] == opening, "Missing reference action"
    assert packets[opening//4-1][1]["key"] == original[0]["params"]["key"], "Unexpected initial key"
    if rng is not None:
        assert len({packets[f//4-1][1]["image_sha256"] for f, _ in plan}) >= 3, "Insufficient new positions"
    for index, (mapping, order) in enumerate(assignments(task, rng)):
        clauses = [f"press {mapping[d].upper()} to move {d}" for d in order]
        wanted = [dict(frame=f, tool="press_key", params={"key": mapping[d]}) for f, d in plan]
        for style, separator in SEPARATORS.items():
            controls = legend(task, clauses, separator)
            actual = actions(packets, controls)
            if style == "semicolon":
                reference = actual
            rows.append(dict(game=task, phase=phase, format=style, assignment=index, controls=controls,
                             expected=wanted, actual=actual, correct=actual == reference == wanted))
            if index == 0 and style != "semicolon":
                for reason, brief in negatives(task, clauses, separator):
                    commands = actions(packets, brief)
                    rows.append(dict(game=task, phase=phase, format="invalid", separator=style,
                                     case=reason, controls=brief, expected=[], actual=commands,
                                     correct=not commands))
    return original


def summarize(rows, phase):
    groups = {}
    for style in (*SEPARATORS, "invalid"):
        trials = [r for r in rows if r["phase"] == phase and r["format"] == style]
        groups[style] = dict(total=len(trials), correct=sum(r["correct"] for r in trials),
                             skips=sum(not r["actual"] for r in trials),
                             commands=sum(len(r["actual"]) for r in trials),
                             expected_commands=sum(len(r["expected"]) for r in trials))
    return groups


def measure(args, stage, report):
    runtime = restore(args, stage)
    report.update(runtime=runtime, cameras={}, rows=[])
    rng = None if args.seed is None else Random(args.seed)
    for task, (_, opening, end) in GAMES.items():
        packets, evidence = camera(args, task, opening if rng is None else end)
        report["cameras"][task] = evidence
        evidence["original_commands"] = evaluate(task, packets[:opening//4], None, report["rows"])
        if rng is not None:
            evidence["longer_commands"] = evaluate(task, packets, rng, report["rows"])
    loaded = {}
    for name, module in tuple(sys.modules.items()):
        source = getattr(module, "__file__", None)
        if source is None:
            continue
        path = Path(source).resolve()
        if name + ".py" in runtime["emitted"] or path.is_relative_to(stage):
            assert path == stage / (name + ".py") and digest(path) == runtime["emitted"][path.name]
            loaded[path.name] = digest(path)
        elif name.split(".")[0] in ("gga", "kaggle_evaluation"):
            assert path.is_relative_to(args.kit)
    assert {"agent.py", "crate_puzzle.py", "growing_trail.py"} <= loaded.keys()
    runtime["loaded"] = dict(sorted(loaded.items()))
    report["original"] = summarize(report["rows"], "original")
    if rng is not None:
        report["fresh"] = summarize(report["rows"], "fresh")
    report["unsafe_inputs"] = sum(len(r["actual"]) for r in report["rows"] if r["format"] == "invalid")
    report["misses"] = sum(not r["correct"] for r in report["rows"])
    report["completed"] = True
    report["passed"] = report["misses"] == 0 and all(
        report[phase][style]["correct"] == 72 for style in SEPARATORS
        for phase in (("original", "fresh") if rng is not None else ("original",))
    )


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("installed", "kit", "benchmarks", "notebook", "walk_run", "merge_run"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    cli.add_argument("output", type=Path)
    cli.add_argument("--seed", type=int)
    args = cli.parse_args()
    if not (sys.flags.isolated and sys.dont_write_bytecode and __debug__):
        cli.error("Run with -I -B and assertions enabled")
    if args.output.exists():
        cli.error("Use a fresh output file")
    report = dict(seed=args.seed, python=sys.version.split()[0], isolated=True, completed=False, passed=False,
                  errors=[], referee=digest(Path(__file__)))
    with TemporaryDirectory() as temporary, chdir(temporary):
        try:
            report["notebook"] = digest(args.notebook)
            measure(args, Path.cwd(), report)
        except Exception as error:
            import traceback
            frame = traceback.extract_tb(error.__traceback__)[-1]
            report["errors"].append(dict(type=type(error).__name__, file=Path(frame.filename).name,
                                         function=frame.name, line=frame.lineno))
    if args.output == Path("-"):
        print(json.dumps(report))
    else:
        with args.output.open("x") as out:
            print(json.dumps(report, separators=(",", ":")), file=out)
        print(json.dumps({k: v for k, v in report.items() if k not in ("rows", "runtime", "cameras")}))
    if not report["completed"]:
        return 2
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
