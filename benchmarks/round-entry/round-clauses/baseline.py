"""After the draw, check how far each wording follows a prior direct-instruction game."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


READER = "c13115552b684040f909cbf448d1a23e25d2f375e9a6480f2a514e74841abdb7"
OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def pinned(path, pin):
    assert digest(path) == pin, path
    return json.loads(path.read_bytes())


def measure(args):
    rounds = args.benchmarks / "round-entry"
    reader = rounds / "round-instructions/compare.py"
    opener = rounds / "single-opening/opening.py"
    assert digest(reader) == READER and digest(opener) == OPENING
    previous = run_path(str(reader))
    source = rounds / "restart-phrases/transfer"
    original = pinned(source / "registration.json", previous["REGISTRATION"])
    prior = pinned(source / "summary.json", previous["SUMMARY"])
    plan = pinned(args.root / "registration.json", args.registration)
    lock = pinned(args.root / "freeze.json", plan["freeze"])
    assert plan["players"] == lock["players"] and plan["names"] == lock["games"]
    args.pin = plan["players"]["candidate"]
    run_path(str(opener))["installed"](args)
    from regrade import Judge

    judge = Judge(args.benchmarks, args.kit, args.cache)
    results = {}
    for game in plan["names"]:
        case = plan["games"][game]
        old = original["games"][game]
        assert all(old[key] == case[key] for key in ("date", "salt", "seed", "source", "viewport", "seconds"))
        folder = source / "games" / game
        report = pinned(folder / "result.json", prior["games"][game]["result"])
        assert report["registration"] == previous["REGISTRATION"] and report["game"] == game
        archive = folder / "pictures.tar.xz"
        assert digest(archive) == report["archive"]["sha256"]
        canonical = old["usual_controls"]
        changed = case["registry"]["controls"]
        assert canonical.split("\n", 1)[1] == changed.split("\n", 1)[1]
        usual = dict(old, registry=dict(old["registry"], controls=canonical))
        targets = dict(direct=canonical, drawn=changed)
        # Isolate the effect of a later retry clause on the initial press.
        # These are diagnostic replays, outside the registered comparison.
        if game in {"parking", "rolls", "notturn"}:
            prefix = "Space is the only button. "
            line, legend = changed.split("\n", 1)
            first = line.removeprefix(prefix).partition(".")[0].partition(",")[0]
            targets["first_clause"] = prefix + first + ".\n" + legend
            targets["direct_first"] = prefix + "Tap Space to start.\n" + legend
        with previous["recordings"](args.benchmarks, archive, report) as cameras:
            results[game] = previous["replay"](judge, cameras["usual"], usual, report["players"]["usual"],
                                               "usual", targets, {key: [] for key in targets})
    return dict(notebook=args.pin, registration=args.registration, original=previous["REGISTRATION"], games=results)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "cache", "build", "root"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("registration")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(measure(cli.parse_args()), indent=2, allow_nan=False))
