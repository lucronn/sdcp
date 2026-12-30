"""Test both versions of the start instruction until the first physical disagreement."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


READER = "c13115552b684040f909cbf448d1a23e25d2f375e9a6480f2a514e74841abdb7"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pinned(path, pin):
    assert digest(path) == pin, path
    return json.loads(path.read_bytes())


def fresh(args, judge, replay):
    """Restore the player's own recording. Change only the retry clause."""
    from evidence import Recordings

    root = args.study
    summary = json.loads((root / "summary.json").read_bytes())
    plan = pinned(root / "registration.json", summary["registration"])
    role, = [key for key, pin in plan["players"].items() if pin == args.pin]
    recorder = Recordings(args.benchmarks)
    games = {}
    for game, case in plan["games"].items():
        folder = root / "episodes" / game
        arm = summary["games"][game]["live"][role]
        report = pinned(folder / (role + ".json"), arm["report"])
        assert report["notebook"] == args.pin and report["registration"] == summary["registration"]
        archive = folder / (role + ".tar.xz")
        assert digest(archive) == report["archive"]["sha256"]
        direct = case["usual_controls"]
        first = case["registry"]["controls"]
        assert first == direct.replace(" or retry after game over", "") != direct
        targets = dict(launch_only=first, direct=direct)
        with TemporaryDirectory() as tmp:
            camera = Path(tmp) / "camera"
            assert recorder.restore(archive, [role], camera) == report["archive"]["pictures"]
            row = replay(judge, camera / role, case, report["recorded"], role,
                         targets, {name: [] for name in targets})
        assert row["replies"]["launch_only"]["matched"] == 299
        games[game] = row["replies"]["direct"]
    return dict(notebook=args.pin, summary=digest(root / "summary.json"), games=games)


def measure(args):
    rounds = args.benchmarks / "round-entry"
    reader = rounds / "round-instructions/compare.py"
    opener = rounds / "single-opening/opening.py"
    assert digest(reader) == READER and digest(opener) == OPENING
    previous = run_path(str(reader))
    source = rounds / "restart-phrases/transfer"
    original = pinned(source / "registration.json", previous["REGISTRATION"])
    prior = pinned(source / "summary.json", previous["SUMMARY"])
    run_path(str(opener))["installed"](args)
    from regrade import Judge

    judge = Judge(args.benchmarks, args.kit, args.cache)
    if args.study:
        return fresh(args, judge, previous["replay"])
    results = {}
    for game in original["names"]:
        old = original["games"][game]
        folder = source / "games" / game
        report = pinned(folder / "result.json", prior["games"][game]["result"])
        assert report["registration"] == previous["REGISTRATION"] and report["game"] == game
        archive = folder / "pictures.tar.xz"
        assert digest(archive) == report["archive"]["sha256"]
        canonical = old["usual_controls"]
        changed = canonical.replace(" or retry after game over", "")
        assert changed.startswith("Space is the only button. Press Space to start.\n")
        assert canonical.split("\n", 1)[1] == changed.split("\n", 1)[1]
        usual = dict(old, registry=dict(old["registry"], controls=canonical))
        targets = dict(direct=canonical, launch_only=changed)
        with previous["recordings"](args.benchmarks, archive, report) as cameras:
            results[game] = previous["replay"](judge, cameras["usual"], usual, report["players"]["usual"],
                                               "usual", targets, {key: [] for key in targets})
        replies = results[game]["replies"]
        assert replies["direct"]["matched"] == 299, game
    assert len(results) == 12
    return dict(notebook=args.pin, original=previous["REGISTRATION"], games=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "cache", "build"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("--study", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(cli.parse_args()), indent=2, allow_nan=False))
