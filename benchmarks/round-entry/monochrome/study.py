"""Compare frozen players on one original and three newly seeded TILTED practices."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


HERE = Path(__file__).resolve().parent
GAME = "tilted"
ROLES = ["parent", "candidate"]
PARENT = "5f1c12431ecd544fe12ce31d12a5beebc9ecdc523bbaded60cc7fe49d7dbc8e3"
REGISTRATION = "262c0dcb2cf89a89f7e2fab6682d3bfe1257b6bef449c4ed5c8324812cafe4c1"
RUNTIME = "a39aa5b0f2f74e8aa6b4feecafa4273239d7ceaad12ebfe1a7e5e1a2ec10e2ce"
HELPERS = {
    "live.py": "a4d78d9749847df01661f06146ec08c50109078e141f11134ac3a6d8a1edfedb",
    "capture.py": "0cea92265f640ee07d82d1a3ca65fc92020f5260a2b8d8e63719a8ee9390e738",
    "panel.py": "90db8a03ffe0a79650eaab2c3693d03e927b94149ecdb4c05a7e074b2443a72e",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def setup(args):
    rounds = args.benchmarks / "round-entry"
    controls, shared = rounds / "named-controls", rounds / "one-key"
    for name, pin in HELPERS.items():
        assert digest(controls / name) == pin, name
    live = run_path(str(controls / "live.py"))
    read = live["read"]
    args.original = read(rounds / "score-feedback/registration.json", REGISTRATION)["games"][GAME]
    clock = read(shared / "freeze.json", RUNTIME)
    for folder, pins in ((args.benchmarks, clock["readers"]), (shared, clock["scorer"])):
        for name, pin in pins.items():
            assert digest(folder / name) == pin, name
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    assert circuit["sdk"](args.kit) == clock["sdk"]
    assert digest(args.source / "practice_notebook.py") == clock["practice"]
    assert digest(args.cache / "bundle.js") == clock["bundle"]
    assert digest(args.cache / "docs" / GAME / "main.js") == args.original["source"]
    sys.path.insert(0, str(shared))
    import panel
    from regrade import Judge

    assert sha256(panel.PAGE.encode()).hexdigest() == clock["page"]
    args.originals = panel
    args.judge = Judge(args.benchmarks, args.kit, args.cache)
    args.books = dict(parent=args.book48, candidate=args.book50)
    args.pins = dict(parent=PARENT, candidate=args.pin50)
    assert args.pin50 != PARENT and {r: digest(p) for r, p in args.books.items()} == args.pins
    args.game = GAME
    return live


def freeze(args, read):
    """Bind the player source, installed modules and verification reports to the draw."""
    parent = args.judge.identity(args.book48)
    trial = args.judge.identity(args.book50)
    files = trial["modules"]
    assert files == {**parent["modules"], "agent.py": files["agent.py"]} and files != parent["modules"]
    manifest = read(args.book50.parent / "build.json")
    patch = digest(HERE / "monochrome.patch")
    assert manifest["files"] == files and manifest["patches"]["monochrome.patch"] == patch
    checks = args.root / "checks"
    path = checks / "qualification.json"
    q = read(path)
    assert q["parent"] == manifest["previous"] == PARENT and q["patch"] == patch
    assert q["notebook"] == manifest["notebook"] == q["normal_rebuild"] == args.pin50
    assert q["agent"] == files["agent.py"] and q["changed"] == ["agent.py"]
    assert q["checks"] == dict(tests=1112, regressions=230, restart=13)
    assert q["road_matches_previous"] and sum(q["retained_road_tests"].values()) == 77
    ledger = checks / "commands.jsonl"
    assert q["commands"] == digest(ledger)
    commands = [json.loads(row) for row in ledger.read_bytes().splitlines()]
    assert len(commands) == 25 and all(row["exit"] == 0 for row in commands)
    for name, pin in q["reports"].items():
        assert digest(checks / name) == pin, name
    reports = {}
    for name in ("motion", "geometry", "aim", "flight", "words", "prior-words", "original", "regression", "sample"):
        report = args.root / (name + ".json")
        data = read(report)
        if name == "sample":
            assert data["passed"] and data["runs"]["challenger"]["notebook"] == args.pin50
            assert len(data["comparison"]) == 4
            assert all(row["qualifies"] and row["matching_controls"] == row["matching_pictures"] == 149
                       for row in data["comparison"].values())
        elif name == "regression":
            assert data["control"] == PARENT and data["candidate"] == args.pin50
            assert data["history"]["matches_fresh"] == 9568 and data["landing"]["matched"] == 4185
        else:
            assert data["notebook"] == args.pin50
        reports[name] = digest(report)
    return dict(players=args.pins, patch=patch, qualification=digest(path), study=digest(Path(__file__)),
                reports=reports,
                original=REGISTRATION, practice=RUNTIME, game=GAME, seconds=[60, 60, 60, 600],
                order=[ROLES, ROLES[::-1], ROLES, ROLES[::-1]], salt="sdcp-monochrome-{comment}-{index}",
                targets=dict(original_gain=True, fresh_minute_wins=2, fresh_minute_gain_percent=20,
                             long_no_loss=True, input_errors=0, exact_replay=True))


def registration(args, lock, index):
    case = dict(args.original, order=lock["order"][index], seconds=lock["seconds"][index])
    if index:
        case["salt"] = lock["salt"].format(comment=args.comment, index=index)
        case["seed"] = crc32(f"{case['salt']}:{GAME}".encode())
    return dict(freeze=digest(args.root / "freeze.json"), public_comment=args.comment, index=index, games={GAME: case})


def summary(args, live, tools, plans):
    totals = Counter(attempts_with_input_errors=0)
    pairs = []
    for index, plan in enumerate(plans):
        args.out, args.cases = args.root / str(index), plan["games"]
        if args.mode == "check":
            for role in args.cases[GAME]["order"]:
                live["verify"](args, tools, GAME, role)
        pair = live["summarize_game"](args, tools, GAME, totals)
        for role, arm in pair["live"].items():
            folder = args.out / "episodes" / GAME
            card = live["read"](folder / (role + ".json"), arm["report"])["recorded"]
            _, views, _ = live["ledger"](tools.reader, folder / (role + ".tar.xz"), role, card)
            arm["minute_pictures"] = sha256("".join(views[:1196]).encode()).hexdigest()
            arm["witnesses"] = {}
            for cutoff in arm["points"]:
                tick = card["scores"][cutoff]["frame"]
                assert 2 <= tick <= 20 * int(cutoff) - 4
                arm["witnesses"][cutoff] = dict(frame=tick, jpegs=views[tick - 2:tick])
        pairs.append(pair)
    assert totals["steps"] == totals["replayed"] == 7792 and totals["receipts"] == 7784
    assert totals["minutes"] == 26 and totals["pictures"] == 31168
    distinct = {r: len({p["live"][r]["minute_pictures"] for p in pairs}) for r in ROLES}
    fresh = {r: sum(p["live"][r]["points"]["60"] for p in pairs[1:]) for r in ROLES}
    fresh["wins"] = sum(p["candidate_minus_parent"]["60"] > 0 for p in pairs[1:])
    passed = (pairs[0]["candidate_minus_parent"]["60"] > 0 and fresh["wins"] >= 2
              and fresh["candidate"] * 5 >= fresh["parent"] * 6
              and pairs[3]["candidate_minus_parent"]["600"] >= 0 and not totals["attempts_with_input_errors"])
    result = dict(players=args.pins, freeze=plans[0]["freeze"], public_comment=args.comment, pairs=pairs,
                  totals=dict(totals), distinct_minute_histories=distinct, fresh=fresh, panel_passed=passed,
                  selected=args.pin50 if passed else PARENT)
    report = args.root / "summary.json"
    if args.mode == "check":
        assert live["read"](report) == result
    else:
        live["save"](report, result)
    return result


def main(args):
    live = setup(args)
    save, read = live["save"], live["read"]
    capture = live["capture"]["capture"]
    if args.mode == "pilot":
        args.out, args.role = args.root / "0", "candidate"
        args.cases = {GAME: dict(args.original, order=ROLES)}
        save(args.out / "registration.json", dict(pilot=True, games=args.cases))
        return capture(args)
    lock = freeze(args, read)
    path = args.root / "freeze.json"
    if args.mode == "freeze":
        return dict(freeze=save(path, lock))
    assert read(path) == lock
    if args.comment is None:
        args.comment = read(args.root / "0/registration.json")["public_comment"]
    assert type(args.comment) is int and args.comment > 0
    plans = [registration(args, lock, i) for i in range(4)]
    assert len({p["games"][GAME]["seed"] for p in plans}) == 4
    for i, plan in enumerate(plans):
        path = args.root / str(i) / "registration.json"
        if args.mode == "register":
            save(path, plan)
        else:
            assert read(path) == plan, path
    if args.mode == "register":
        return [p["games"][GAME]["seed"] for p in plans]
    tools = live["helpers"](args)
    if args.mode in ("summary", "check"):
        return summary(args, live, tools, plans)
    args.out, args.cases = args.root / str(args.index), plans[args.index]["games"]
    if args.mode == "record":
        first, second = args.cases[GAME]["order"]
        if args.role == second:
            assert (args.out / "scratch" / GAME / first / "valid.json").is_file(), "Record first arm first"
        return capture(args)
    return live["verify"](args, tools, GAME, args.role)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("pilot", "freeze", "register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "book48", "book50"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin50")
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    cli.add_argument("--comment", type=int)
    cli.add_argument("--index", type=int, choices=range(4))
    cli.add_argument("--role", choices=ROLES)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if options.mode in ("record", "pack") and (options.index is None or options.role is None):
        cli.error("Specify --index and --role")
    if options.mode == "register" and options.comment is None:
        cli.error("Register with --comment ID")
    if options.mode == "pilot" and (options.index not in (None, 0) or options.role not in (None, "candidate")):
        cli.error("Pilot only the candidate on the original seed")
    print(json.dumps(main(options), indent=2, allow_nan=False))
