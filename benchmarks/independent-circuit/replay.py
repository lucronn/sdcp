"""Replay the registered notebook and count which decision paths produced its actions."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import chdir
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


driver = run_path(str(Path(__file__).with_name("circuit.py")))
read, save, digest = driver["read"], driver["save"], driver["digest"]


def traced_camera(camera, stage, paths, opening):
    """Group decisions by tool and return sites, outside the timed browser run."""
    sites = []
    readers = {"target_colors", "crossing_keys", "swap_gesture", "requested_pair",
               "paddle_controls", "rally_bindings", "crate_rule"}

    def observe(frame, event, value):
        if event != "return":
            return
        code = frame.f_code
        if code.co_name not in {"decide", "step", "act", "target_action", "roam"} and code.co_name not in readers:
            return
        source = Path(code.co_filename)
        if source.parent != stage:
            return
        if code.co_name in readers:
            if not paths:
                # target_colors returns (target, exclusions), including (None, None) on failure.
                bound = bool(value[0]) if code.co_name == "target_colors" and isinstance(value, tuple) else bool(value)
                opening.append(dict(file=source.name, function=code.co_qualname, line=frame.f_lineno, bound=bound))
            return
        sites.append((source.name, code.co_qualname, frame.f_lineno))

    def turns(*args):
        prior = sys.getprofile()
        for packet in camera(*args):
            sites.clear()
            sys.setprofile(observe)
            try:
                yield packet
            finally:
                sys.setprofile(prior)
            assert sites and sites[-1][1] == "Agent.step"
            paths[packet[0]["tool"], tuple(sites)] += 1

    return turns


def replay(args):
    lab, benchmarks, book = args.lab, args.benchmarks, args.book
    assert digest(lab / "registration.json") == args.registration
    plan = read(lab / "registration.json")
    assert all(plan[k] == v for k, v in driver["inputs"](benchmarks, args.kit).items())
    pin = digest(book)
    role, = (key for key, value in plan["books"].items() if value == pin)
    report = read(lab / "results.json")
    assert report["registration"] == args.registration
    helpers = run_path(str(benchmarks / "board-starts/replay.py"))
    for path, signature in helpers["READERS"].items():
        assert digest(benchmarks / path) == signature, path
    stage = Path.cwd()
    receipts = run_path(str(benchmarks / "notebook-receipts/replay.py"))
    modules = receipts["restore"](book, benchmarks / helpers["CELLS"], stage)
    assert modules == plan["agents"][role]
    sys.path[:0] = [str(stage), str(args.kit)]
    code = ["".join(c["source"]) for c in read(book)["cells"] if c["cell_type"] == "code"]
    native = run_path(str(benchmarks / "disc-captures/proof.py"))["compile_helpers"](code[-2])
    assert len(native) == {"ranked": 7, "practice": 8}[role]
    camera = run_path(str(benchmarks / helpers["CAMERA"]))["camera_turns"]
    games = {}
    for name, case in plan["cases"].items():
        folder = lab / "pairs" / f"{name}-{role}"
        card = report["games"][name]["players"][role]
        assert card["notebook"] == pin and card["agent"] == modules["agent.py"]
        assert all(digest(folder / path) == sig for path, sig in card["evidence"].items())
        brief = dict(case, **case["registry"])
        paths = Counter()
        opening = []
        observed = traced_camera(camera, stage, paths, opening)
        game = helpers["replay"](folder, brief, pin, modules["agent.py"], observed)
        assert game["controls"] == card["calls"] and game["ordered_requests"] == card["ordered_requests"]
        assert sum(paths.values()) == game["calls"]
        decision_paths = []
        for (tool, sites), count in paths.items():
            locations = [dict(file=file, function=method, line=line) for file, method, line in sites]
            decision_paths.append(dict(tool=tool, count=count, returns=locations))
        games[name] = dict(game, opening_readers=opening, decision_paths=decision_paths)
    loaded = receipts["loaded_files"](stage, modules, args.kit)
    totals = {key: sum(game[key] for game in games.values())
              for key in ("calls", "matching_actions", "verified_pictures", "receipts")}
    assert tuple(totals.values()) == (894, 894, 3576, 888)
    return dict(role=role, notebook=pin, registration=args.registration, modules=modules,
                native=native, games=games, loaded=sorted(loaded), **totals)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "book", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("--registration", required=True)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Use python -I -B with assertions enabled")
    with TemporaryDirectory() as temp, chdir(temp):
        result = replay(args)
    save(args.output, result)
    print(result["role"], result["matching_actions"], "matches")
