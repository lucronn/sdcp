"""Exercise the installed candidate on the original questions and 32 unmodified histories."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


PINS = {
    "retained.json": "9ef9ba114b265c6f6fe3b8930baae371e0c19ec543fb6e82dbcfb3b2b39852f8",
    "gestures-candidate.json": "b03a7fca6ac9cc9a868495c7cbfe641c21166378558cf4d15684302e62ddfb88",
    "counter.json": "5bc70860c43fdc95d4387797d9d2cdf18db7ecd51a3f061e700ea5c51d495860",
    "puzzles-candidate.json": "a1460944a7a1129f776b36e59cb08d2ba901f45e3ed7b809205dc9c51b915903",
    "episodes/summary.json": "577ca5a83742e61627b0e464d68d23796d213b4e5abd1018c12b673763192797",
    "replay-candidate.json": "c54fb01456fe07c6105a2d57118a6049b1be364e91d9f9b57c90cabb514f6317",
}


def controls(args, prior, reference):
    args.seed = reference["puzzles-candidate.json"]["seed"]
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "opening.json"
        run([sys.executable, "-I", "-B", prior.parent / "first-round/test_play.py",
             args.benchmarks, args.kit, args.build, output, args.pin], check=True, stdout=-1)
        retained = json.loads(output.read_bytes())
    gestures = run_path(str(prior / "gestures.py"))["compare"](args)
    counter = run_path(str(prior / "test_counter.py"))["test"](args)
    puzzles = run_path(str(prior / "puzzles.py"))["check"](args)
    for name, result in (("retained.json", retained), ("gestures-candidate.json", gestures),
                         ("counter.json", counter), ("puzzles-candidate.json", puzzles)):
        identifier = "notebook" if name == "puzzles-candidate.json" else "player"
        assert reference[name][identifier] == reference["replay-candidate.json"]["notebook"]
        assert json.loads(json.dumps(result)) == reference[name] | {identifier: args.pin}, name
    return dict(openings=retained["retained"], checks=sum(map(len, retained["checks"].values())),
                launch=gestures["launch_taps"], fire=gestures["fire_taps"],
                conflicts=gestures["conflicts_skipped"], disruptions=len(counter["disruptions"]),
                questions=puzzles["totals"], deck=puzzles["deck"])


def check(args):
    prior = args.benchmarks / "round-entry/still-questions"
    replay = run_path(str(prior / "replay.py"))
    reference = {key: replay["pinned"](prior / key, pin) for key, pin in PINS.items()}
    summary = reference["episodes/summary.json"]
    plan = replay["pinned"](prior / "registration.json", summary["registration"])
    freeze = replay["pinned"](prior / "freeze.json", plan["freeze"])
    original = reference["replay-candidate.json"]
    replay["library"]["opening"]["installed"](args)
    from agent import Agent
    from evidence import Recordings

    checks = controls(args, prior, reference)
    reader = Recordings(args.benchmarks)
    persistent = Agent()
    games = {}
    for name, folder, card, role, live in replay["sessions"](summary, freeze, "candidate", True):
        archive = folder / "pictures.tar.xz"
        assert name == card["game"] and name not in games
        assert replay["digest"](archive) == card["archive"]["sha256"]
        with TemporaryDirectory() as tmp:
            camera = Path(tmp) / "camera"
            assert reader.restore(archive, card["order"], camera) == card["archive"]["pictures"]
            result = replay["compare"](args, persistent, camera / role, card["players"][role], live)
        result["recorded_role"] = role
        assert json.loads(json.dumps(result)) == original["games"][name], name
        games[name] = result
    decisions = sum(row["requests"] for row in games.values())
    assert len(games) == 32 and decisions == 9568
    return dict(notebook=args.pin, previous=original["notebook"], controls=checks,
                decisions=decisions, resets=len(games) - 1, games=games)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(check(cli.parse_args()), indent=2, allow_nan=False))
