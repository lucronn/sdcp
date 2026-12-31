"""Assign held-out retries from R68 alone and replay six one-minute pairs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zlib import crc32


SOURCE = "099feb0f329a451b56dc34f663549e83eaf22ab4d9cf4378c793ff67251b8122"
SELECTED = "24d765d4f4b78f1ac17f31f8148ddc6cc775785e7309508a469236c6a0ea3402"
STEERING = "bdc7d661833d0c0c07b861658b3badf876f311a1094f6ae1b652a4ce53f6a5f3"
SHORT_PRESS = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
GAMES = ("divarr", "twhols", "parking", "rolls", "rwheel", "notturn")
ROLES = ("parent", "candidate")
PARENT = "3d481bc60b7346b86893efe7fe0cc6cc2a48672b37d9093b6f3c8d084257c997"
SALT = "press-meaning-{comment}"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def choose(examples, results):
    # The pinned grader iterates the mixed deck, then practice, in file order.
    retries, skipped, matched = [], [], []
    assert len(results) == 48
    for (suite, number, text, policy), row in zip(examples, results, strict=True):
        assert type(row["id"]) is type(number)
        assert (row["suite"], row["id"], row["expected"]) == (suite, number, policy)
        forms = row["decisions"]
        assert set(forms) == {"labelled", "written"}
        assert all(isinstance(group, list) and len(group) == 3 for group in forms.values())
        replies = forms["labelled"] + forms["written"]
        assert row["matched"] is (replies == [policy] * 6)
        if policy == "retry":
            line = (suite, number, text)
            retries.append(line)
            if replies == ["skip"] * 6:
                skipped.append(line)
            elif row["matched"]:
                matched.append(line)
    assert len(retries) == 24
    selected = skipped[:3] + matched[:1]
    remaining = [line for line in retries if line not in selected]
    return selected + remaining[:4 - len(selected)]


def registration(args, read):
    freeze = digest(args.out / "freeze.json")
    lock = read(args.out / "freeze.json", freeze)
    assert lock["scripts"]["study.py"] == digest(Path(__file__))
    assert lock["players"] == args.pins and lock["salt"] == SALT
    assert lock["source"] == SOURCE and lock["games"] == list(GAMES)
    assert lock["selected"] == SELECTED
    assert type(args.comment) is int and args.comment > 0

    rounds = args.benchmarks / "round-entry"
    source = read(rounds / "short-press/registration.json", SOURCE)
    assert source["names"] == list(GAMES)
    grid = read(rounds / "known-grid/outcome.json", SELECTED)
    assert grid["selected"] == "candidate" and grid["notebook"] == PARENT == args.pins["parent"]

    grade = Path(__file__).with_name("grade.py")
    assert digest(grade) == lock["scripts"]["grade.py"]
    blind = run_path(str(grade))["grader"](args.benchmarks, lock)
    held_parent = digest(args.out / "held-parent.json")
    parent = read(args.out / "held-parent.json", held_parent)
    assert parent["notebook"] == PARENT
    assert (parent["deck"], parent["heads"]) == (blind.MIXED, blind.HEADS)
    assert parent["reference"] == blind.HISTORICAL
    reference = read(rounds / "monochrome/words.json", blind.HISTORICAL)
    assert parent["camera"] == reference["camera"]
    lines = choose(blind.examples(args.out), parent["results"])

    salt = SALT.format(comment=args.comment)
    seeds = {case["seed"] for case in source["games"].values()}
    seeds.update(pair["seed"] for pair in grid["pairs"].values())
    games = {}
    for index, name in enumerate(GAMES):
        original = source["games"][name]
        assert original["game"] == name
        seed = crc32(f"{salt}:{name}".encode())
        assert seed not in seeds
        seeds.add(seed)
        order = ROLES if index % 2 == 0 else ROLES[::-1]
        case = dict(original, salt=salt, seed=seed, seconds=60, order=list(order))
        if index < len(lines):
            suite, number, text = lines[index]
            _, legend = original["usual_controls"].split("\n", 1)
            controls = f"Space is the only button. {text}\n{legend}"
            case["registry"] = dict(original["registry"], controls=controls)
            case["instruction"] = dict(suite=suite, id=number)
        games[name] = case
    return dict(freeze=freeze, public_comment=args.comment, players=args.pins, names=list(GAMES),
                games=games, held_parent=held_parent, deck=blind.MIXED, heads=blind.HEADS)


def main(args):
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "short-press/study.py"
    assert digest(helper) == SHORT_PRESS
    load = run_path(str(helper))["load"]
    steering = load(rounds / "steering-return/study.py", STEERING)
    runner = load(rounds / "opening-timing/study.py", steering.RUNNER)
    # The original runner checks the kit, notebooks, registration bytes and capture order.
    runner.PARENT = PARENT
    runner.registration = registration
    runner.summary = steering.summary
    args.book50, args.book52, args.pin52 = args.parent, args.candidate, args.pin
    return runner.main(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("mode", choices=("register", "record", "pack", "summary", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "parent", "candidate"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("comment", type=int)
    cli.add_argument("out", type=lambda p: Path(p).resolve())
    cli.add_argument("--game", choices=GAMES)
    cli.add_argument("--role", choices=ROLES)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    if options.comment <= 0:
        cli.error("Supply a positive public comment number")
    if options.mode in ("record", "pack"):
        if options.game is None or options.role is None:
            cli.error("Specify --game and --role")
    elif options.game is not None or options.role is not None:
        cli.error("Only record and pack take --game and --role")
    print(json.dumps(main(options), indent=2, allow_nan=False))
