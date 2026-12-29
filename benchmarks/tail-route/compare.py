"""Grade three paired ten-minute runs from the delivered camera and organizer ledgers."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


PARENT = "6df76b4427c2d61c353c86af0ab027373985820981fa918289edd5e19370ba4d"
REFEREE = "6d2a35ec0bd1412f425be3fae3dd8f70112bd7bc2cff69932228183c1ac4e245"
CAMERA = "d7fad3b1fa0668f5fcf3e0b5ab4fa9c52e06dd732ac71c937933617c84fa5fdb"
BOARDS = {"tall": "field_b", "wide": "field_a", "fresh": "field_b"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def referee(benchmarks):
    """Keep the published camera, timing, outcome and pairing checks in a private namespace."""
    path = benchmarks / "trail-escape/compare.py"
    require(digest(path) == REFEREE, "Different trail referee")
    spec = spec_from_file_location("trail_referee", path)
    parent = module_from_spec(spec)
    spec.loader.exec_module(parent)
    return parent


def frozen(lab, ref):
    path = lab / "freeze.json"
    plan = json.loads(path.read_bytes())
    require(plan["judge"] == digest(Path(__file__))
            and plan["replay"] == digest(Path(__file__).with_name("replay.py")), "Changed readers")
    books = plan["notebooks"]
    require(books["parent"] == PARENT != books["trial"], "Wrong notebook pair")
    cases = plan["cases"]
    require(cases.keys() == BOARDS.keys(), "Missing or extra game")
    for name, game in BOARDS.items():
        case = cases[name]
        salt = case["salt"]
        require(case["game"] == game and case["date"] == ref.DATES[game]
                and isinstance(salt, str) and salt.strip() and (salt != "gga-v1") == (name == "fresh")
                and case["seed"] == crc32(f"{salt}:{game}".encode()), "Wrong course: " + name)
    require(len({case["seed"] for case in cases.values()}) == 3, "Repeated seed")
    return plan


def identity(book, expected, cells, ref):
    raw = book.read_bytes()
    require(sha256(raw).hexdigest() == expected, "Notebook differs from registration")
    notebook = json.loads(raw)
    code = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
    modules = dict(cells.python_cells(notebook))
    require(len(modules) == 34 and len(code) == 36, "Missing notebook cells")
    trail, = (c for c in notebook["cells"] if c["id"] == "growing-trail")
    packed = cells.packed_source("growing_trail.py", modules["growing_trail.py"])
    require("".join(trail.pop("source")) == packed, "Unexpected trail cell")
    hashes = {name: sha256(body).hexdigest() for name, body in modules.items()}
    return dict(notebook=expected, agent=hashes["agent.py"], growing_trail=hashes["growing_trail.py"],
                modules=len(hashes), modules_sha256=ref.manifest(hashes),
                outside_trail_sha256=ref.manifest(notebook), code_sha256=sha256(json.dumps(code).encode()).hexdigest())


def clock(case, run, official):
    """Use the registered salt for each pair, including the independent draw."""
    require(run["game"] == official["game_id"] == case["game"] and run["practice_date"] == case["date"]
            and run["practice_seed_salt"] == case["salt"] and run["seed"] == official["seed"] == case["seed"],
            "Run differs from the frozen course")
    render, cadence = official["render_stats"], official["cadence_stats"]
    grid = run["decision_grid"]
    require(run["minutes"] == 10 and run["game_s"] == official["elapsed_s"] == render["game_s"] == 600
            and run["wall_capped_s"] is render["wall_capped_s"] is None and render["headless"]
            and official["picture_stats"]["drawn"] == 12000 and run["last_observation_s"] == 599.8
            and run["steps"] == official["steps"] == cadence["replies"] == grid["observed_points"] == 2999
            and (grid["first_frame"], grid["last_frame"], grid["grid_frames"]) == (4, 11996, 4)
            and grid["unobserved_points"] == grid["gaps"] == 0, "Incomplete ten-minute game")
    for record, keys in (
        (run, ("refused", "dropped", "agent_errors")),
        (official, ("action_errors", "dropped")),
        (render, ("input_timeouts", "hangs")),
        (cadence, ("refused", "replaced", "dropped", "reloads", "relaunches")),
    ):
        require(all(record[key] == 0 for key in keys), "Organizer or input failure")
    return dict(game=run["game"], date=run["practice_date"], seed=run["seed"], salt=run["practice_seed_salt"],
                seconds=600, rendered=12000, browser=render["browser"], renderer=render["gl_renderer"],
                input_timeouts=render["input_timeouts"])


def decision(name, parent, trial):
    delta = {key: trial[key] - parent[key] for key in ("pickups", "maximum_body", "pictured_resets")}
    minimum = 159 if name == "tall" else (95 * parent["pickups"] + 99) // 100
    limit = 0 if name == "tall" else parent["pictured_resets"]
    criteria = dict(pickups=trial["pickups"] >= minimum, resets=trial["pictured_resets"] <= limit)
    if name == "tall":
        criteria["maximum_body"] = trial["maximum_body"] >= 126
    return dict(passed=all(criteria.values()), criteria=criteria, delta=delta,
                minimum_pickups=minimum, maximum_resets=limit)


def pair(folder, name, case, ref, books, games, reader, camera):
    # The older referee assumes the same salt for every game. Override only its clock
    # on this isolated import so measure() checks the actual fresh organizer seed.
    ref.clock = partial(clock, case)
    cards, turns, pictures = {}, {}, {}
    for role, book in books.items():
        run = folder / role
        installed = run / "notebook"
        live = json.loads((installed / "listening.json").read_bytes())
        files = {path.name: digest(path) for path in installed.glob("*.py")}
        require(live["notebook_sha256"] == book["notebook"] and ref.manifest(files) == book["modules_sha256"],
                f"Wrong serving notebook or Python files in {name}/{role}")
        card, rows, timeline = ref.measure(run, book, games, reader)
        wire = camera(run, 20)
        require({tick: frame["jpeg"] for tick, frame in wire.items()} == timeline,
                f"Wire and camera timelines disagree in {name}/{role}")
        cards[role], turns[role], pictures[role] = card, rows, timeline
    change, prefix = ref.prefix(cards["parent"], cards["trial"], turns["parent"], turns["trial"],
                                pictures["parent"], pictures["trial"])
    result = dict(**cards, prefix=prefix, **decision(name, **cards))
    if change is not None:
        result["fork"] = {
            role: ref.following(folder / role, cards[role], turns[role], pictures[role], change, reader)
            for role in books
        }
    return result


def compare(args):
    ref = referee(args.benchmarks)
    plan = frozen(args.lab, ref)
    games = ref.fixture(args.kit)
    sys.path.insert(0, str(args.kit))
    from kaggle_evaluation.core.relay import Client

    source = args.benchmarks / "unfamiliar-paddle/camera_replay.py"
    require(digest(source) == CAMERA, "Different camera reader")
    camera = partial(run_path(str(source))["verified_pictures"], serialize=partial(Client.serialize_request, None))
    reader = ref.module(args.benchmarks / "growing-trail/measure_trail.py", ref.READER)
    cells = ref.module(args.benchmarks / "submission-output/compact-policy-sources/notebook_imports.py", ref.CELLS)
    books = {role: identity(path, plan["notebooks"][role], cells, ref)
             for role, path in (("parent", args.parent_book), ("trial", args.trial_book))}
    require(books["parent"]["outside_trail_sha256"] == books["trial"]["outside_trail_sha256"]
            and books["parent"]["growing_trail"] != books["trial"]["growing_trail"]
            and books["trial"]["code_sha256"] == plan["code"], "Expected an isolated trail revision")
    cases = {}
    for name in args.only or BOARDS:
        result = pair(args.lab / name, name, plan["cases"][name], ref, books, games, reader, camera)
        cases[name] = result
        for role in books:
            print(name, role, {k: result[role][k] for k in ("pickups", "maximum_body", "pictured_resets")}, flush=True)
    cards = [result[role] for result in cases.values() for role in books]
    totals = dict(steps=sum(c["turns"] for c in cards), pictures=sum(c["pictures"] for c in cards),
                  receipts=sum(c["receipts"] for c in cards),
                  input_timeouts=sum(c["settings"]["input_timeouts"] for c in cards))
    require(tuple(totals.values()) == (2999 * len(cards), 11996 * len(cards), 2998 * len(cards), 0),
            "Incomplete comparison")
    complete = cases.keys() == BOARDS.keys()
    passed = complete and all(result["passed"] for result in cases.values())
    outcome = "interim"
    if complete:
        outcome = "qualified" if passed else "measured_miss"
    return dict(freeze_sha256=digest(args.lab / "freeze.json"), notebooks=plan["notebooks"], cases=cases,
                inputs=dict(referee=REFEREE, camera=CAMERA, reader=ref.READER, notebook_imports=ref.CELLS,
                            organizer=ref.ORGANIZER, python_sources=ref.SDK, asset=ref.ASSET, games=ref.GAMES),
                totals=totals, eligible=complete, passed=passed, outcome=outcome)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("lab", "benchmarks", "kit", "parent_book", "trial_book", "output"):
        cli.add_argument(arg, type=lambda value: Path(value).resolve())
    cli.add_argument("--only", nargs="+", choices=BOARDS, help="Inspect completed pairs before all six runs finish")
    args = cli.parse_args()
    if not __debug__:
        cli.error("Use Python with assertions enabled")
    report = compare(args)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2, allow_nan=False), file=out)
    print(report["outcome"], report["totals"])
    if not all(pair_result["passed"] for pair_result in report["cases"].values()):
        raise SystemExit(1)
