"""Run the experimental player under a familiar game's original clock."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory


def paths(parser):
    for field in ("benchmarks", "kit", "source", "cache", "build", "results"):
        parser.add_argument(field, type=lambda path: Path(path).resolve())


def inputs(args):
    sys.path[:0] = [str(args.benchmarks / "round-entry" / d) for d in ("score-feedback", "one-key")]
    from qualify import CANDIDATE
    from panel import digest, read
    from regrade import Judge
    from rematch import PREVIOUS

    registration = args.benchmarks / "round-entry/one-key/registration.json"
    assert digest(registration) == PREVIOUS
    plan = read(registration)
    assert digest(registration.with_name("freeze.json")) == plan["freeze"]
    judge = Judge(args.benchmarks, args.kit, args.cache)
    book = args.build / "sdcp-contest.ipynb"
    player = judge.identity(book)
    build = read(args.build / "build.json")
    assert build["previous"] == CANDIDATE and build["notebook"] == player["notebook"]
    assert build["files"] == player["modules"] and not read(args.build / "imports.json")["errors"]
    assert all(digest(args.build / "modules" / n) == pin for n, pin in player["modules"].items())
    return judge, plan, player


def capture(args):
    record(args, *inputs(args), "turn")


def record(args, judge, plan, player, role):
    from evidence import Recordings
    from match import play
    from panel import digest, read
    from registry import save

    if len(set(args.names)) != len(args.names) or not set(args.names) <= plan["games"].keys():
        raise ValueError("Supply distinct games from the verified panel")
    args.results.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as books:
        args.books = Path(books)
        copyfile(args.build / "sdcp-contest.ipynb", args.books / f"{role}.ipynb")
        for name in args.names:
            case = plan["games"][name]
            failures = []
            live, score = play(args, judge, case, role, player, failures)
            folder = args.results / name
            if not folder.exists():
                with TemporaryDirectory(dir=args.results) as tmp:
                    stage = Path(tmp) / "result"
                    stage.mkdir()
                    archive = Recordings(args.benchmarks).pack({role: live}, stage / "pictures.tar.xz")
                    save(stage / "capture.json", dict(game=name, player=player, card=score[0],
                                                       invalid=failures, archive=archive))
                    stage.rename(folder)
            saved = read(folder / "capture.json")
            assert saved["card"] == score[0] and saved["player"] == player and saved["invalid"] == failures
            assert digest(folder / "pictures.tar.xz") == saved["archive"]["sha256"]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    paths(parser)
    parser.add_argument("scratch", type=lambda path: Path(path).resolve())
    parser.add_argument("names", nargs="+")
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    capture(parser.parse_args())
