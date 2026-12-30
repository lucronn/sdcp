"""Freeze, run and regrade the two registered practice games through the organizer interface."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "still-questions"
DELAY = HERE.parent / "late-skip"
earlier = run_path(str(STUDY / "play.py"))
panel, practice = earlier["panel"], earlier["practice"]
arguments, digest, pinned, qualification, read, require, save, verify_files = (
    panel[key] for key in ("arguments", "digest", "pinned", "qualification", "read", "require", "save", "verify_files")
)
PREVIOUS = "c54024287179daebbee0da7fc3f8c4ee9d3501da49814ae00b6108ef37680f71"
SOURCES = ("build.py", "qualify.py", "visual-cues.patch", "live.py", "boards.py", "motion.py", "question.py",
           "history.py", "intervals.py")


def prepare(args):
    require(HERE == args.benchmarks / "round-entry/visual-cues", "Run beside the registered helpers")
    for path in (args.output, getattr(args, "episodes", args.output)):
        require(not path.is_relative_to(args.benchmarks) or path.is_relative_to(HERE), "Earlier study directory")
        require(not path.is_relative_to(args.kit) and not path.is_relative_to(args.cache), "Protected inputs")
    prior = pinned(DELAY / "freeze.json", PREVIOUS)
    previous = pinned(STUDY / "registration.json", prior["previous_registration"])
    rules = pinned(STUDY / "freeze.json", previous["freeze"])
    verify_files(DELAY, prior["source"])
    verify_files(STUDY, rules["source"])
    verify_files(args.benchmarks, rules["helpers"])
    verify_files(DELAY, {"checks/qualification.json": prior["qualification"],
                         "repeat.py": "a1e6517945fa2d8a00b6177bd591d056653538c5b144da0d65c330eafad8fe61",
                         "skip_delay.py": "284257df020f51c8e4f1ca77f4038ddd0a7d2630021333ab2ecd328874f48b81",
                         "test_faults.py": "522d42fa558fc65fd3d988e5b07def5c1eee2fbfcefe5a5ec088922096d4ddad"})
    original = pinned(panel["PREVIOUS"] / "registration.json", rules["previous_registration"])
    base = pinned(panel["PREVIOUS"] / "freeze.json", original["freeze"])
    games, judge = panel["rematches"](args, original, base)
    require(games == previous["games"] == rules["games"], "Changed practice inputs")
    games = {name: dict(case, order=case["order"][::-1]) for name, case in games.items()}
    players = {role: judge.identity(getattr(args, role)) for role in ("parent", "candidate")}
    parent, candidate = players["parent"], players["candidate"]
    require(parent == prior["players"]["candidate"], "Expected revision 41 as the reference")
    source = {name: digest(HERE / name) for name in SOURCES}
    receipt = HERE / "checks/qualification.json"
    qualified = qualification(receipt)
    commands = list(map(json.loads, (receipt.parent / "commands.jsonl").read_bytes().splitlines()))
    scripts = {row["check"]: row["script"] for row in commands}
    require(len(scripts) == len(commands) == 25 and all(row["exit"] == 0 for row in commands)
            and scripts["build-release"] == scripts["build-copy"] == source["build.py"], "Wrong build evidence")
    require(qualified["parent"] == parent["notebook"] and qualified["notebook"] == candidate["notebook"]
            and qualified["patch"] == source["visual-cues.patch"] and qualified["qualifier"] == source["qualify.py"],
            "Changed qualification or players")
    require(qualified["agent"] != parent["modules"]["agent.py"]
            and candidate["modules"] == {**parent["modules"], "agent.py": qualified["agent"]},
            "Expected only the qualified agent.py to change")
    timing = {k: rules[k] for k in ("practice_lock", "seconds", "fps", "grid_frames", "max_relay_ms_exclusive",
                                    "checkpoints", "minimum_consecutive_score_frames")}
    targets = dict(puzzles=32, controls=32, minimum_correct=28, maximum_false_answers=0,
                   rematch_minimum_wins=1, rematch_maximum_losses=0)
    return dict(players=players, source=source, qualification=digest(receipt), previous=PREVIOUS,
                puzzle_seed="Public registration comment ID", targets=targets, games=games, **timing), judge


def replay(args, judge, reader, game, lock):
    """Check the exact sequence against a separate, clean installation of each notebook."""
    sys.path.insert(0, str(args.source))
    participant = run_path(str(args.benchmarks / "unfamiliar-paddle/camera_replay.py"))["participant"]
    folder = args.episodes / "games" / game
    card = read(folder / "capture.json")
    archive = folder / "pictures.tar.xz"
    require(digest(archive) == card["archive"]["sha256"], "Wrong replay archive")
    results = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        require(reader.restore(archive, card["order"], root) == card["archive"]["pictures"], "Wrong images")
        for role in card["order"]:
            data = card["players"][role]
            installed = Path(tmp) / role
            actions, wires = sha256(), sha256()
            with participant(args.source, args.kit, getattr(args, role), installed) as (client, identity):
                judge.installed(installed, lock["players"][role])
                stream = judge.camera(root / role, data["steps"], client.serialize_request)
                for tick, (row, context, _, _, request) in zip(range(4, 1200, 4), stream, strict=True):
                    reply = client.send("predict", request)
                    require(row["frame"] == tick and not (reply.get("meta") or {}).get("error")
                            and (reply["tool"], reply["params"]) == (row["tool"], row["params"]),
                            f"Changed {game} {role} reply at {tick}")
                    actions.update(json.dumps([row["tool"], row["params"]], sort_keys=True).encode() + b"\n")
                    wires.update(bytes.fromhex(context["wire_sha256"]))
            require(identity == data["notebook"] and wires.hexdigest() == data["ordered_requests"], "Changed inputs")
            results[role] = dict(matching=data["steps"], replies=actions.hexdigest(), ordered_requests=wires.hexdigest())
    return results


def main():
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for mode in ("freeze", "register", "capture", "summary", "check"):
        sub = modes.add_parser(mode, allow_abbrev=False)
        arguments(sub)
        if mode == "register":
            sub.add_argument("freeze_pin")
            sub.add_argument("comment", type=int)
        elif mode != "freeze":
            sub.add_argument("registration_sha")
            sub.add_argument("episodes", type=lambda p: Path(p).resolve())
        if mode == "capture":
            sub.add_argument("game")
            sub.add_argument("--retry-invalid", action="store_true")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    lock, judge = prepare(args)
    if args.mode == "freeze":
        print(save(args.output / "freeze.json", lock))
        return
    if args.mode == "register":
        plan = panel["register"](args, lock, args.freeze_pin, args.comment)
        print(save(args.output / "registration.json", plan))
        return
    plan = pinned(args.output / "registration.json", args.registration_sha)
    expected = panel["register"](args, lock, plan["freeze"], plan["public_comment"])
    require(plan == expected, "Changed registration")
    from evidence import Recordings

    reader = Recordings(args.benchmarks)
    if args.mode == "capture":
        require(args.game in plan["names"], "Unregistered game")
        case = plan["games"][args.game]
        practice["capture"](args, case, lock, judge, reader)
        earlier["measure_game"](args, case, lock, judge, reader)
        return
    report = earlier["summarize"](args, plan, lock, judge, reader)
    report["verified_replies"] = {name: replay(args, judge, reader, name, lock) for name in plan["names"]}
    path = args.episodes / "summary.json"
    if args.mode == "check":
        require(read(path) == report, "Regraded cameras or fresh notebook decisions differ")
    else:
        save(path, report)
    print(digest(path), report["rematch_candidate_vs_parent"], "target", report["rematch_target_met"], report["totals"])


if __name__ == "__main__":
    main()
