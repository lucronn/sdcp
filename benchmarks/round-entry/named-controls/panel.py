"""Freeze the written-control comparison, then register one public draw and all twelve runs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from os import link
from pathlib import Path
import re
from runpy import run_path
import sys
from tempfile import NamedTemporaryFile


HERE = Path(__file__).resolve().parent
R46 = "f3adbbfa91a902505b2d66a3630846a2a656e35c928b2cdcefae46396b3910e8"
QUALIFIED = "7b7ee0cec1af9c32aec2d440862be789d272e3adb23b99067ed991b7483037c7"
PREVIOUS = "304326afaaef5ca4989b98f4d7fb88e547e3101402c9ecb7e4058b2b7b825f2e"
KNOWN = ["divarr", "parking", "bwalls", "dmissile"]
ROLES = ["parent", "candidate"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path, pin=None):
    raw = path.read_bytes()
    if pin is not None and sha256(raw).hexdigest() != pin:
        raise ValueError(f"Changed {path.name}")
    return json.loads(raw)


def save(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(raw)
        tmp.flush()
        try:
            link(tmp.name, path)
        except FileExistsError:
            if path.read_bytes() != raw:
                raise ValueError(f"Changed {path.name}")
    return sha256(raw).hexdigest()


def written(case, heading, exposure, order):
    _, legend = case["registry"]["controls"].split("\n", 1)
    prefix, *parts = re.split(r"\[(Tap|Press|Hold|Release)\]", legend)
    assert not prefix.strip() and parts
    lines = [heading]
    for gesture, purpose in zip(parts[::2], parts[1::2], strict=True):
        text = " ".join(purpose.split()).lower().rstrip(".").strip()
        assert text and "[" not in text and "]" not in text
        lines.append(f"{gesture} Space to {text}.")
    registry = dict(case["registry"], controls="\n".join(lines))
    usual = case.get("usual_controls", case["registry"]["controls"])
    return dict(case, registry=registry, labelled_controls=heading + "\n" + legend,
                usual_controls=usual, exposure=exposure, order=order)


def practice(args, previous, prior, latest):
    rounds = args.benchmarks / "round-entry"
    earlier = rounds / "single-opening"
    registry = read(earlier / "registration.json", previous["REGISTRATION"])
    frozen = read(earlier / "freeze.json", registry["freeze"])
    args.originals, args.judge, pool, available = previous["practice"](args, registry, frozen)
    from registry import encoded

    runtime = read(rounds / "one-key/freeze.json", prior["practice_lock"])
    assert digest(args.cache / "bundle.js") == runtime["bundle"]
    assert sha256(args.originals.PAGE.encode()).hexdigest() == runtime["page"]
    assert all(prior[k] == value for k, value in available.items())
    assert latest["fresh"] == ["count", "dmissile"]
    for name in latest["fresh"]:
        spec = pool.pop(name)
        assert all(spec[k] == latest["games"][name][k] for k in ("group", "source"))
    excluded = sorted(set(available["excluded"]) | set(latest["fresh"]))
    remaining = dict(sorted(Counter(spec["group"] for spec in pool.values()).items()))
    assert len(excluded) == 42 and remaining == {"hold": 2, "tap": 4}
    return pool, dict(excluded=excluded, remaining=remaining, pool=encoded(pool))


def prepare(args):
    rounds = args.benchmarks / "round-entry"
    latest = read(rounds / "first-round/registration.json", PREVIOUS)
    prior = read(rounds / "first-round/freeze.json", latest["freeze"])
    for name, pin in prior["helpers"].items():
        if name.endswith("/panel.py"):
            assert digest(args.benchmarks / name) == pin
    script = rounds / "first-round/panel.py"
    assert digest(script) == prior["source"]["panel.py"]
    previous = run_path(str(script))
    pool, available = practice(args, previous, prior, latest)
    players = {role: args.judge.identity(book) for role, book in args.books.items()}
    parent, candidate = players["parent"], players["candidate"]
    assert {role: player["notebook"] for role, player in players.items()} == args.pins
    assert args.pin47 != R46
    original = rounds / "flight-time/checks/qualification.json"
    assert digest(original) == QUALIFIED
    base = previous["qualification"](original)
    assert base["notebook"] == R46 and base["agent"] == parent["modules"]["agent.py"]
    source = {name: digest(HERE / name) for name in
              ("build.py", "qualify.py", "named-controls.patch", "panel.py", "capture.py", "live.py", "language.py")}
    receipt = args.out / "checks/qualification.json"
    qualified = previous["qualification"](receipt)
    assert qualified["notebook"] == args.pin47 and qualified["parent"] == R46
    assert qualified["agent"] != base["agent"] and qualified["qualifier"] == source["qualify.py"]
    assert qualified["patch"] == source["named-controls.patch"]
    assert candidate["modules"] == {**parent["modules"], "agent.py": qualified["agent"]}
    commands = list(map(json.loads, (receipt.parent / "commands.jsonl").read_bytes().splitlines()))
    scripts = {command["check"]: command["script"] for command in commands}
    assert all(command["exit"] == 0 for command in commands)
    assert scripts["build-release"] == scripts["build-copy"] == source["build.py"]

    def cases(folder):
        return read(rounds / folder / "registration.json", prior["previous_registrations"][folder])["games"]

    familiar = {**cases("restart-phrases/transfer"), **latest["games"]}
    heading = cases("round-instructions")["vbomb"]["registry"]["controls"].split("\n", 1)[0]
    known = {}
    for index, name in enumerate(KNOWN):
        case = familiar[name]
        assert case["seconds"] == 60 and name in available["excluded"]
        first = case["registry"]["controls"].split("\n", 1)[0]
        known[name] = written(case, first, "known", prior["fresh_orders"][index % 2])
    rules = {k: prior[k] for k in ("practice_lock", "fps", "grid_frames", "max_relay_ms_exclusive",
                                    "minimum_consecutive_score_frames", "selection", "seed", "fresh_orders")}
    targets = dict(consistent_retry=42, consistent_first=10, adverse_activations=0, labelled_losses=0,
                   known_minimum_wins=1, known_maximum_losses=0, fresh_minimum_wins=1, fresh_maximum_losses=0,
                   invalid_inputs=0, exact_server_replay=True, compare_labelled_actions=True)
    recipe = ("Preserve the known heading or use the VBOMB heading. Keep each original label and purpose in "
              "order. Write one line per gesture as '<Gesture> Space to <purpose>.' Collapse purpose whitespace, "
              "lowercase it and trim final periods.")
    lock = dict(players=players, source=source, qualification=digest(receipt), parent_qualification=QUALIFIED,
                previous_registration=PREVIOUS, known=KNOWN, familiar_cases=known, fresh_heading=heading,
                controls_recipe=recipe, fresh_seconds=600, checkpoint_seconds=60, targets=targets,
                **available, **rules)
    return lock, pool


def register(args, lock, pool, pin, comment):
    assert read(args.out / "freeze.json", pin) == lock
    assert type(comment) is int and comment > 0
    games = lock["familiar_cases"].copy()
    fresh = []
    for index, group in enumerate(("tap", "hold")):
        choices = [name for name, item in pool.items() if item["group"] == group]
        name = min(choices, key=lambda key: (sha256(f"{comment}:{key}".encode()).digest(), key))
        case = args.originals.case(name, pool[name], lock["fresh_seconds"])
        games[name] = written(case, lock["fresh_heading"], "fresh", lock["fresh_orders"][index])
        fresh.append(name)
    return dict(freeze=pin, public_comment=comment, names=list(games), known=lock["known"], fresh=fresh, games=games)


def arguments(mode="panel"):
    cli = ArgumentParser(description=__doc__ if mode == "panel" else None)
    if mode == "panel":
        cli.add_argument("mode", choices=("freeze", "register", "check"))
    if mode == "live":
        cli.add_argument("mode", choices=("pack", "check", "summary"))
    for name in ("benchmarks", "kit", "source", "cache", "book46", "book47"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("pin47")
    cli.add_argument("out", type=lambda p: Path(p).resolve())
    if mode == "panel":
        cli.add_argument("freeze_sha", nargs="?")
        cli.add_argument("comment", nargs="?", type=int)
    else:
        cli.add_argument("game", nargs="?")
        cli.add_argument("role", choices=ROLES, nargs="?")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    if mode == "panel":
        if args.mode == "register":
            if not args.freeze_sha or not args.comment or args.comment < 1:
                cli.error("register requires FREEZE_SHA and a positive public COMMENT number")
        elif args.freeze_sha is not None:
            cli.error("Only register accepts FREEZE_SHA and COMMENT")
    elif mode == "live" and args.mode == "summary" and args.game is not None:
        cli.error("summary covers the whole panel")
    elif (args.game is None) != (args.role is None) or (mode == "capture" and args.game is None):
        cli.error("Select a game and role")
    args.books = dict(parent=args.book46, candidate=args.book47)
    args.pins = dict(parent=R46, candidate=args.pin47)
    args.freeze, pool = prepare(args)
    if mode == "panel" and args.mode == "freeze":
        return args
    if mode == "panel" and args.mode == "register":
        args.registration = register(args, args.freeze, pool, args.freeze_sha, args.comment)
    else:
        args.registration = read(args.out / "registration.json")
        record = args.registration
        assert register(args, args.freeze, pool, record["freeze"], record["public_comment"]) == record
    args.cases = args.registration["games"]
    if mode != "panel" and args.game is not None and args.game not in args.cases:
        cli.error("Select a registered game and role")
    return args


if __name__ == "__main__":
    args = arguments()
    if args.mode == "freeze":
        print(save(args.out / "freeze.json", args.freeze), "freeze.json", args.freeze["remaining"])
    elif args.mode == "register":
        print(save(args.out / "registration.json", args.registration), "registration.json", list(args.cases))
    else:
        print(digest(args.out / "registration.json"), "registration.json", list(args.cases))
