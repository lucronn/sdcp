"""Freeze the two installed players, puzzle tests and conditions of the two live rematches."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "first-round"
base = run_path(str(PREVIOUS / "panel.py"))
arguments, digest, pinned, qualification, read, require, save, verify_files = (
    base[key] for key in ("arguments", "digest", "pinned", "qualification", "read", "require", "save", "verify_files")
)
REGISTRATION = "304326afaaef5ca4989b98f4d7fb88e547e3101402c9ecb7e4058b2b7b825f2e"
SUMMARY = "d96beb2841f5c6faae6e7b84e0b1334f8f89bfe2a7726cf183a8bb611fa299f4"
SOURCES = ("build.py", "qualify.py", "still-questions.patch", "gestures.py", "puzzles.py", "test_counter.py",
           "panel.py", "play.py")


def rematches(args, previous, prior):
    """Reuse the registered sources and briefs. Only the two returning games are needed."""
    shared = args.benchmarks / "round-entry/one-key"
    runtime = pinned(shared / "freeze.json", prior["practice_lock"])
    verify_files(args.benchmarks, runtime["readers"])
    verify_files(shared, runtime["scorer"])
    verify_files(args.cache, {"bundle.js": runtime["bundle"], **runtime["notices"]})
    sdk = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))["sdk"](args.kit)
    require(sdk == runtime["sdk"] and digest(args.source / "practice_notebook.py") == runtime["practice"],
            "Changed organizer kit or practice recorder")
    sys.path.insert(0, str(shared))
    from regrade import Judge

    summary = pinned(PREVIOUS / "episodes/summary.json", SUMMARY)
    require(summary["registration"] == REGISTRATION and previous["fresh"] == ["count", "dmissile"],
            "Different revision 39 recordings")
    games = {}
    for name in previous["fresh"]:
        case = previous["games"][name]
        game = summary["games"][name]
        require(case["game"] == name and case["order"] == game["order"] and case["seed"] == game["seed"]
                and case["seconds"] == 60, "Wrong rematch conditions")
        verify_files(args.cache, {f"docs/{name}/main.js": case["source"]})
        verify_files(PREVIOUS / "episodes/games" / name, {"capture.json": game["capture"],
                                                         "pictures.tar.xz": game["archive"]["sha256"]})
        games[name] = dict(case, exposure="rematch", order=case["order"][::-1])
    return games, Judge(args.benchmarks, args.kit, args.cache)


def prepare(args):
    require(HERE == args.benchmarks / "round-entry/still-questions", "Run beside the published helpers")
    for path in (args.output, getattr(args, "episodes", args.output)):
        require(not path.is_relative_to(args.benchmarks) or path.is_relative_to(HERE), "Earlier benchmark directory")
        require(not path.is_relative_to(args.cache) and not path.is_relative_to(args.kit), "Protected organizer data")
    previous = pinned(PREVIOUS / "registration.json", REGISTRATION)
    prior = pinned(PREVIOUS / "freeze.json", previous["freeze"])
    helpers = {**prior["helpers"], **{f"round-entry/first-round/{k}": v for k, v in prior["source"].items()}}
    helpers["round-entry/first-round/replay.py"] = "3ec2ac0803a0da46a5e0b21eb3ebee6abb409e285aa30a78e3e2e56b1b2ab73b"
    verify_files(args.benchmarks, helpers)
    verify_files(PREVIOUS, {"checks/qualification.json": prior["qualification"]})
    games, judge = rematches(args, previous, prior)
    source = {name: digest(HERE / name) for name in SOURCES}
    players = {role: judge.identity(getattr(args, role)) for role in ("parent", "candidate")}
    parent, candidate = players["parent"], players["candidate"]
    require(parent == prior["players"]["candidate"], "Expected the qualified revision 39 parent")
    receipt = HERE / "checks/qualification.json"
    qualified = qualification(receipt)
    commands = list(map(json.loads, (receipt.parent / "commands.jsonl").read_bytes().splitlines()))
    scripts = {row["check"]: row["script"] for row in commands}
    require(all(row["exit"] == 0 for row in commands)
            and scripts["build-release"] == scripts["build-copy"] == source["build.py"], "Wrong build evidence")
    require(qualified["parent"] == parent["notebook"] and qualified["notebook"] == candidate["notebook"],
            "Qualification is for a different pair of notebooks")
    require(qualified["patch"] == source["still-questions.patch"] and qualified["qualifier"] == source["qualify.py"],
            "Different patch or qualifier")
    require(qualified["agent"] != parent["modules"]["agent.py"]
            and candidate["modules"] == {**parent["modules"], "agent.py": qualified["agent"]},
            "Expected only the qualified agent.py to change")
    rules = {k: prior[k] for k in ("practice_lock", "seconds", "fps", "grid_frames", "max_relay_ms_exclusive",
                                  "checkpoints", "minimum_consecutive_score_frames")}
    targets = dict(puzzles=32, controls=32, minimum_correct=28, maximum_false_answers=0,
                   rematch_minimum_wins=1, rematch_maximum_losses=0)
    lock = dict(players=players, source=source, helpers=helpers, qualification=digest(receipt),
                previous_registration=REGISTRATION, previous_summary=SUMMARY, previous_freeze=previous["freeze"],
                puzzle_seed="Public freeze comment ID", targets=targets, games=games, **rules)
    return lock, judge


def register(args, lock, freeze_pin, comment):
    require(pinned(args.output / "freeze.json", freeze_pin) == lock, "Wrong frozen study")
    require(type(comment) is int and comment > 0, "Expected a positive public comment number")
    return dict(freeze=freeze_pin, public_comment=comment, names=list(lock["games"]), games=lock["games"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    arguments(modes.add_parser("freeze"))
    sub = modes.add_parser("register")
    arguments(sub)
    sub.add_argument("freeze_sha")
    sub.add_argument("comment", type=int)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    lock, _ = prepare(args)
    if args.mode == "freeze":
        print(save(args.output / "freeze.json", lock), "freeze.json", list(lock["games"]))
    else:
        plan = register(args, lock, args.freeze_sha, args.comment)
        print(save(args.output / "registration.json", plan), "registration.json", plan["names"])
