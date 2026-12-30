"""Freeze revision 35 and its qualified successor, then register two fresh games and their wording."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-instructions"
base = run_path(str(PREVIOUS / "panel.py"))
arguments, digest, pinned, read, require, save = (
    base[key] for key in ("arguments", "digest", "pinned", "read", "require", "save")
)
PARENT = "647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f"
REGISTRATION = "2b3b4163bbbd3bf2e5785bb2c039cf16dc4d66c6fdd0ce73d85def6b5abcc908"
SOURCES = ("panel.py", "play.py", "replay.py", "outcome.py", "qualify.py", "test_roles.py",
           "round-roles.patch", "focused.json")


def verify_files(root, pins):
    for name, pin in pins.items():
        require(digest(root / name) == pin, f"Changed study input {name}")


def practice(args, prior, previous):
    rounds = args.benchmarks / "round-entry"
    shared = rounds / "one-key"
    runtime = pinned(shared / "freeze.json", prior["practice_lock"])
    verify_files(args.benchmarks, runtime["readers"])
    verify_files(shared, runtime["scorer"])
    verify_files(args.benchmarks, prior["helpers"])
    verify_files(PREVIOUS, prior["source"])
    sdk = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))["sdk"](args.kit)
    require(sdk == runtime["sdk"] and digest(args.source / "practice_notebook.py") == runtime["practice"],
            "Changed kit or practice recorder")
    sys.path.insert(0, str(shared))
    import panel as originals
    from registry import encoded
    from regrade import Judge

    require(Path(originals.__file__).resolve() == shared / "panel.py", "Wrong practice panel")
    games, rejected = originals.inventory(args.cache)
    require(encoded(games) == runtime["eligible"] and rejected == runtime["excluded"], "Changed practice pool")
    used = set(prior["excluded"])
    pool = {name: case for name, case in games.items() if name not in used}
    require(encoded(pool) == prior["pool"], "Changed prior pool")
    for name in previous["fresh"]:
        require(pool.pop(name)["group"] == previous["games"][name]["group"], "Wrong prior group")
        used.add(name)
    counts = dict(sorted(Counter(case["group"] for case in pool.values()).items()))
    require(len(used) == 36 and counts == {"hold": 5, "tap": 7}, "Unexpected unused games")
    return originals, Judge(args.benchmarks, args.kit, args.cache), pool, dict(
        excluded=sorted(used), remaining=counts, pool=encoded(pool))


def focused_lines():
    lines = read(HERE / "focused.json")
    require(isinstance(lines, list) and lines and all(isinstance(s, str) and s.strip() for s in lines),
            "Expected focused lifecycle instructions")
    return lines


def prepare(args):
    rounds = args.benchmarks / "round-entry"
    previous = pinned(rounds / "round-instructions/registration.json", REGISTRATION)
    prior = pinned(rounds / "round-instructions/freeze.json", previous["freeze"])
    language = {**prior["language_sources"], "round-instructions/deck.json": previous["deck"]}
    verify_files(rounds, language)
    verify_files(rounds, {f"{n}/registration.json": p for n, p in prior["previous_registrations"].items()})
    originals, judge, pool, available = practice(args, prior, previous)
    players = {role: judge.identity(getattr(args, role)) for role in ("parent", "candidate")}
    require(players["parent"] == prior["players"]["candidate"] and players["parent"]["notebook"] == PARENT,
            "Expected the revision 35 parent")
    source = {name: digest(HERE / name) for name in SOURCES}
    # Reproduce the public freeze using the published receipt, including its host-specific timings.
    receipt = rounds / "round-roles/checks/qualification.json"
    qualified = read(receipt)
    verify_files(receipt.parent, {**qualified["reports"], "commands.jsonl": qualified["commands"]})
    candidate = players["candidate"]
    require(qualified["parent"] == PARENT and qualified["notebook"] == candidate["notebook"] != PARENT
            and qualified["agent"] == candidate["modules"]["agent.py"]
            and qualified["patch"] == source["round-roles.patch"], "Wrong qualification or candidate")
    tests = read(receipt.parent / "instructions-candidate.json")
    require(tests["notebook"] == candidate["notebook"] and tests["focused_deck"] == source["focused.json"],
            "Different focused cases or test notebook")
    helpers = {**prior["helpers"], **{f"round-entry/round-instructions/{n}": p for n, p in prior["source"].items()}}
    for name in ("round-entry/round-instructions/compare.py", "round-entry/build.py",
                 "round-entry/tap-response/build.py", "round-entry/one-key/restore.py",
                 "round-entry/late-road-reply/qualify.py", "round-entry/late-road-reply/test_late.py",
                 "round-entry/restart-phrases/test_restart.py", "round-entry/round-instructions/test_round.py",
                 "notebook-receipts/check_imports.py", "notebook-headroom/verify_cells.py", "target-roles/regressions.py"):
        helpers[name] = digest(args.benchmarks / name)
    for folder, suites in run_path(str(rounds / "late-road-reply/qualify.py"))["ROAD_SUITES"].items():
        for suite in suites:
            name = f"{folder}/test_{suite}.py"
            helpers[name] = digest(args.benchmarks / name)
    rules = {key: prior[key] for key in ("practice_lock", "seconds", "fps", "grid_frames", "max_relay_ms_exclusive",
                                        "checkpoints", "minimum_consecutive_score_frames", "selection", "seed",
                                        "fresh_orders", "targets")}
    lock = dict(players=players, source=source, qualification=digest(receipt), helpers=helpers,
                language_sources=language, previous_freeze=previous["freeze"],
                previous_registrations={**prior["previous_registrations"], "round-instructions": REGISTRATION},
                focused_lines=len(focused_lines()), trajectory_check=dict(
                    games=["divarr", "parking"], plays="All eligible lines and one canonical control per game.",
                    measure="Count lines matching all 299 physical actions on both archived canonical recordings."),
                uniqueness="Reject and replace normalized duplicates within the deck or against the prior evaluator's "
                           "exclusions, revision 35 deck, qualification headings or focused.json. Casefold and "
                           "join ASCII alphanumeric runs with one space.",
                phrase="Tap uses author 1 and hold author 2. Take zero-based eligible index SHA-256(decimal comment "
                       "ID, colon, group) as a big-endian integer modulo 8. Preserve the legend and goal.",
                **available, **rules)
    return lock, pool, originals, judge


def checked_deck(benchmarks, path):
    rounds = benchmarks / "round-entry"
    deck = base["checked_deck"](benchmarks, path)
    normalized = run_path(str(rounds / "control-reader/train.py"))["normalized"]
    prior = read(rounds / "round-instructions/deck.json")
    seen = {normalized(s) for author in prior for lines in author.values() for s in lines}
    seen.update(map(normalized, focused_lines()))
    tested = read(rounds / "round-roles/checks/instructions-candidate.json")
    seen.update(normalized(row["heading"]) for row in tested["adverse"] + tested["role_checks"])
    for i, author in enumerate(deck, 1):
        for group, lines in author.items():
            for j, line in enumerate(lines, 1):
                require(line.isprintable() and normalized(line) not in seen,
                        f"Replace seen or invalid line at author {i}, {group} {j}")
    return deck


def register(args, lock, pool, originals, freeze_pin, nonce):
    require(pinned(args.output / "freeze.json", freeze_pin) == lock, "Wrong frozen study")
    require(type(nonce) is int and nonce > 0, "Expected public comment number")
    deck_pin = digest(args.deck)
    deck = checked_deck(args.benchmarks, args.deck)
    require(digest(args.deck) == deck_pin, "Deck changed during validation")

    def key(label):
        return sha256(f"{nonce}:{label}".encode()).digest()

    games = {}
    for i, group in enumerate(base["GROUPS"]):
        names = [name for name, case in pool.items() if case["group"] == group]
        name = min(names, key=lambda n: (key(n), n))
        item = originals.case(name, pool[name], lock["seconds"])
        usual = item["registry"]["controls"]
        heading, legend = usual.split("\n", 1)
        require(heading == base["PREFIX"] + base["ORIGINAL"], "Changed original brief")
        index = int.from_bytes(key(group), "big") % 8
        item["registry"]["controls"] = base["PREFIX"] + deck[i]["eligible"][index] + "\n" + legend
        games[name] = dict(item, usual_controls=usual, order=lock["fresh_orders"][i],
                           exposure="fresh", author=i + 1, sentence=index + 1)
    return dict(freeze=freeze_pin, public_comment=nonce, deck=deck_pin,
                names=list(games), fresh=list(games), games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    arguments(modes.add_parser("freeze"))
    sub = modes.add_parser("register")
    arguments(sub)
    sub.add_argument("freeze_sha")
    sub.add_argument("comment", type=int)
    sub.add_argument("deck", type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    lock, pool, originals, _ = prepare(args)
    if args.mode == "freeze":
        print(save(args.output / "freeze.json", lock), "freeze.json", lock["remaining"])
    else:
        plan = register(args, lock, pool, originals, args.freeze_sha, args.comment)
        print(save(args.output / "registration.json", plan), "registration.json", plan["names"])
