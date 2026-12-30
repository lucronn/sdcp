"""Freeze revisions 37 and 38, then register two unused games and their independent instructions."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-roles"
base = run_path(str(PREVIOUS / "panel.py"))
arguments, digest, pinned, read, require, save, verify_files = (
    base[key] for key in ("arguments", "digest", "pinned", "read", "require", "save", "verify_files")
)
PARENT = "6f6929b9b267e0605abb3c23d69b7afcc0882cd98e33470c91c2c5c1d5c024f1"
REGISTRATION = "a8586f3bae709988eff96ab2d2a5d5c85c1f4f98794548d5236197eef484a079"
SUMMARY = "367547cdaabe709f58bb392c2c75cc11703b6c4449c254f01fa015a9a885cfee"
SOURCES = ("build.py", "qualify.py", "panel.py", "play.py", "single-opening.patch", "opening.py", "outcome.py")
TARGETS = dict(opening_minimum_positives=12, opening_improvement_over_parent=True,
               forbidden_openings=0, repeated_presses=0, fresh_minimum_wins=1, fresh_maximum_losses=0)


def practice(args, prior, previous):
    rounds = args.benchmarks / "round-entry"
    earlier = pinned(rounds / "round-instructions/registration.json", base["REGISTRATION"])
    frozen = pinned(rounds / "round-instructions/freeze.json", earlier["freeze"])
    originals, judge, pool, available = base["practice"](args, frozen, earlier)
    from registry import encoded

    require(all(prior[k] == v for k, v in available.items()), "Changed revision 37 practice cohort")
    used = set(prior["excluded"])
    require(previous["fresh"] == previous["names"] == ["rps", "tpunch"], "Wrong revision 37 games")
    for name in previous["fresh"]:
        item = pool.pop(name)
        case = previous["games"][name]
        require(item["source"] == case["source"] and item["group"] == case["group"], "Wrong prior game")
        used.add(name)
    counts = dict(sorted(Counter(item["group"] for item in pool.values()).items()))
    require(len(used) == 38 and counts == {"hold": 4, "tap": 6}, "Unexpected unused games")
    return originals, judge, pool, dict(excluded=sorted(used), remaining=counts, pool=encoded(pool))


def qualification(path):
    receipt = read(path)
    require(all(Path(name).name == name and name.endswith(".json") for name in receipt["reports"]),
            "Invalid report path")
    verify_files(path.parent, {**receipt["reports"], "commands.jsonl": receipt["commands"]})
    return receipt


def prepare(args):
    rounds = args.benchmarks / "round-entry"
    old = rounds / "round-roles"
    for path in (args.output, getattr(args, "episodes", args.output)):
        require(not path.is_relative_to(args.benchmarks) or path.is_relative_to(rounds / "single-opening"),
                "Keep results outside the earlier benchmark studies")
        require(not path.is_relative_to(args.kit) and not path.is_relative_to(args.cache),
                "Keep results outside the organizer kit and practice cache")
    previous = pinned(old / "registration.json", REGISTRATION)
    prior = pinned(old / "freeze.json", previous["freeze"])
    verify_files(PREVIOUS, prior["source"])
    helpers = {**prior["helpers"], **{f"round-entry/round-roles/{n}": p for n, p in prior["source"].items()}}
    helpers["round-entry/round-roles/opening.py"] = "78095305127ccacb5f229dc82d8cfbeaf97d7e7cdd74439c05d3d980cef1ea4a"
    verify_files(args.benchmarks, helpers)
    language = {**prior["language_sources"], "round-roles/deck.json": previous["deck"]}
    verify_files(rounds, language)
    verify_files(rounds, {f"{n}/registration.json": p for n, p in prior["previous_registrations"].items()})
    old_receipt = old / "checks/qualification.json"
    require(digest(old_receipt) == prior["qualification"] and qualification(old_receipt)["notebook"] == PARENT,
            "Wrong revision 37 qualification")
    summary = pinned(old / "episodes/summary.json", SUMMARY)
    require(summary["registration"] == REGISTRATION and summary["players"]["candidate"] == PARENT,
            "Wrong revision 37 recordings")
    for name in previous["names"]:
        game = summary["games"][name]
        verify_files(old / "episodes/games" / name, {"capture.json": game["capture"],
                                                    "pictures.tar.xz": game["archive"]["sha256"]})
    originals, judge, pool, available = practice(args, prior, previous)
    players = {role: judge.identity(getattr(args, role)) for role in ("parent", "candidate")}
    parent, candidate = players["parent"], players["candidate"]
    require(parent == prior["players"]["candidate"] and parent["notebook"] == PARENT, "Wrong parent")
    source = {name: digest(HERE / name) for name in SOURCES}
    receipt = rounds / "single-opening/checks/qualification.json"
    qualified = qualification(receipt)
    scripts = {record["check"]: record["script"] for record in
               map(json.loads, (receipt.parent / "commands.jsonl").read_bytes().splitlines())}
    require(scripts["build-release"] == scripts["build-copy"] == source["build.py"], "Changed notebook builder")
    probe = read(HERE / "probe.json")
    require(probe["player"] == candidate["notebook"] and len(probe["focused"]) == 34
            and set(probe["revision37"]) == set(previous["names"]), "Wrong opening evidence")
    require(qualified["parent"] == PARENT and qualified["notebook"] == candidate["notebook"] != PARENT
            and qualified["agent"] == candidate["modules"]["agent.py"] != parent["modules"]["agent.py"]
            and qualified["patch"] == source["single-opening.patch"] and qualified["qualifier"] == source["qualify.py"]
            and candidate["modules"] == {**parent["modules"], "agent.py": qualified["agent"]},
            "Different candidate, patch or qualification")
    rules = {key: prior[key] for key in ("practice_lock", "seconds", "fps", "grid_frames", "max_relay_ms_exclusive",
                                        "checkpoints", "minimum_consecutive_score_frames", "selection", "seed",
                                        "fresh_orders", "phrase")}
    lock = dict(players=players, source=source, qualification=digest(receipt), helpers=helpers,
                probe=digest(HERE / "probe.json"),
                language_sources=language, previous_freeze=previous["freeze"], previous_summary=SUMMARY,
                previous_registrations={**prior["previous_registrations"], "round-roles": REGISTRATION},
                uniqueness=prior["uniqueness"] + " Also exclude the revision 37 deck and revision 38 development lines.",
                targets=TARGETS, **available, **rules)
    return lock, pool, originals, judge


def check_prior_lines(benchmarks, path):
    rounds = benchmarks / "round-entry"
    normalized = run_path(str(rounds / "control-reader/train.py"))["normalized"]
    prior = read(rounds / "round-roles/deck.json")
    seen = {normalized(s) for author in prior for lines in author.values() for s in lines}
    cases = run_path(str(HERE / "opening.py"))["CASES"]
    seen.update(normalized(line) for _, line, _ in cases)
    seen.update(map(normalized, (
        "Start a round with one tap of Space.", "Press Space to start.", "Tap Space once to start.",
        "A single tap of Space starts the round.", "Ready to begin? Tap Space.", "Tap space to begin the game.",
        "To start the first game, tap Space.", "To begin, tap Space once.",
        "Tap Space to start. After you lose, Tab starts the next round.",
    )))
    deck = read(path)
    require(isinstance(deck, list) and len(deck) == 2, "Expected two ordered authors")
    for i, author in enumerate(deck, 1):
        require(isinstance(author, dict) and set(author) == {"eligible", "adverse"}, "Wrong author groups")
        for group, lines in author.items():
            require(isinstance(lines, list) and len(lines) == 8, "Expected eight instructions per group")
            for j, line in enumerate(lines, 1):
                value = normalized(line) if isinstance(line, str) else ""
                require(value and value not in seen,
                        f"Replace invalid or revision 37 instruction at author {i}, {group} {j}")


def register(args, lock, pool, originals, freeze_pin, nonce):
    deck_pin = digest(args.deck)
    check_prior_lines(args.benchmarks, args.deck)
    # Keep the original duplicate exclusions, cohort draw and wording draw together.
    plan = base["register"](args, lock, pool, originals, freeze_pin, nonce)
    require(plan["deck"] == deck_pin, "Deck changed during validation")
    return plan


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
