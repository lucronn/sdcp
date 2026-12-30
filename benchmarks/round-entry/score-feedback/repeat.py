"""Check all six rematches with the release or the returned player and reconstruct its choices on the same packets."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def repeat(args):
    from qualify import CANDIDATE
    from evidence import Recordings
    from panel import digest, read
    from regrade import Judge
    from rematch import PREVIOUS
    from trace_play import trace
    from verify import replay

    judge = Judge(args.benchmarks, args.kit, args.cache)
    archive = Recordings(args.benchmarks)
    previous = args.benchmarks / "round-entry/one-key/registration.json"
    assert digest(previous) == PREVIOUS
    player = judge.identity(args.notebook)
    identity = {"release": CANDIDATE}
    if args.hosted:
        host = read(args.hosted)
        assert host["release_notebook"] == CANDIDATE and host["status"] == "COMPLETE"
        assert host["returned_sha256"] == player["notebook"]
        assert read(args.hosted.with_name("files.json")) == player["modules"]
        identity["returned"] = player["notebook"]
    else:
        assert player["notebook"] == CANDIDATE
    assert all(digest(args.modules / n) == pin for n, pin in player["modules"].items())

    sys.path.insert(0, str(args.source))
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    games = {}
    with TemporaryDirectory() as tmp:
        stage = Path(tmp).resolve() / "server"
        with server(args.source, args.kit, args.notebook, stage) as (client, _):
            judge.installed(stage, player)
            for name, case in read(previous)["games"].items():
                root = args.results / name
                run = read(root / "result.json")
                capture = read(root / "capture.json")
                original = capture["player"]
                assert original["notebook"] == CANDIDATE
                assert original["modules"] == player["modules"]
                assert digest(root / "capture.json") == run["capture"]
                assert digest(root / "pictures.tar.xz") == capture["archive"]["sha256"]
                with TemporaryDirectory(dir=tmp) as scratch:
                    archived = Path(scratch)
                    n = archive.restore(root / "pictures.tar.xz", ["r29"], archived)
                    assert n == capture["archive"]["pictures"]
                    source = archived / "r29"
                    card = judge.measure(source, case, "r29", original)[0]
                    assert card == run["player"]
                    report = replay(client, judge, source, card)
                    elapsed = report.pop("latency")
                    print(name, report["matched"], elapsed, file=sys.stderr, flush=True)
                    assert elapsed["at_least_200_ms"] == 0
                    report["feedback"] = trace(judge, source, card, args.modules)
                    games[name] = dict(result=digest(root / "result.json"), **report)
            judge.installed(stage, player)
    matched = sum(game["matched"] for game in games.values())
    assert matched == 6 * 299
    return dict(previous=PREVIOUS, **identity, matched=matched, games=games)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--hosted", type=lambda p: Path(p).resolve(),
                        help="Require this private run's returned notebook and module digests")
    for field in ("benchmarks", "kit", "source", "cache", "modules", "notebook", "results"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(HERE), str(args.benchmarks / "round-entry/one-key")]
    print(json.dumps(repeat(args), indent=2, allow_nan=False))
