"""Run and independently restore the six fixed players on the registered draw."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from draw import ORDER, common, checked, paths


def compare(results):
    from regrade import prefix

    assert results.keys() == set(ORDER)
    players = {role: results[role][0] for role in ORDER}
    pairs = {f"{a}-{b}": prefix(results[a], results[b]) for a, b in combinations(ORDER, 2)}
    return dict(players=players, comparisons=pairs)


def capture(args, judge, case, players, output):
    from evidence import Recordings
    from match import play
    from panel import digest, read
    from registry import save

    failures, folders, results = [], {}, {}
    for role in case["order"]:
        folders[role], results[role] = play(args, judge, case, role, players[role], failures)
    result = dict(registration=args.pin, game=case["game"], order=case["order"],
                  invalid=failures, **compare(results))
    if output.exists():
        saved = read(output / "result.json")
        assert digest(output / "pictures.tar.xz") == saved["archive"]["sha256"]
        assert dict(result, archive=saved["archive"]) == saved
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        result["archive"] = Recordings(args.benchmarks).pack(folders, stage / "pictures.tar.xz")
        save(stage / "result.json", result)
        stage.rename(output)
    print(case["game"], "complete", result["archive"], flush=True)


def replay_game(args, judge, case, players, root):
    from evidence import Recordings
    from panel import digest, read
    from registry import save
    from trace_play import trace
    from verify import replay

    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    name = case["game"]
    result = read(root / "result.json")
    assert result["registration"] == args.pin and result["game"] == name and result["order"] == case["order"]
    archive = root / "pictures.tar.xz"
    receipt = result["archive"]
    assert digest(archive) == receipt["sha256"] and archive.stat().st_size == receipt["bytes"]
    assert receipt["roles"] == len(ORDER)
    grades, replies = {}, {}
    with TemporaryDirectory() as tmp:
        restored = Path(tmp).resolve()
        count = Recordings(args.benchmarks).restore(archive, case["order"], restored)
        assert count == receipt["pictures"]
        for role in case["order"]:
            book = args.books / f"{role}.ipynb"
            player = players[role]
            assert digest(book) == player["notebook"]
            folder = restored / role
            grades[role] = judge.measure(folder, case, role, player)
            card = grades[role][0]
            assert card == result["players"][role]
            stage = restored / f"server-{role}"
            with server(args.source, args.kit, book, stage) as (client, _):
                judge.installed(stage, player)
                answer = replay(client, judge, folder, card)
                judge.installed(stage, player)
            print(name, role, answer["matched"], answer["latency"], flush=True)
            assert answer["latency"]["at_least_200_ms"] == 0
            if role == "r29":
                answer["feedback"] = trace(judge, folder, card, args.modules)
            replies[role] = answer
    assert result == dict(result, **compare(grades))
    report = dict(result=digest(root / "result.json"), game=name, replays=replies)
    path = root / "replay.json"
    if args.record and not path.exists():
        save(path, report)
        return
    recorded = read(path)
    for role, entry in recorded["replays"].items():
        assert entry["latency"]["at_least_200_ms"] == 0
        replies[role]["latency"] = entry["latency"]
    assert recorded == report


def run(args):
    sys.path.insert(0, str(args.benchmarks / "round-entry/one-key"))
    from panel import digest
    from regrade import Judge

    judge = Judge(args.benchmarks, args.kit, args.cache)
    plan, lock = checked(args, judge)
    if not set(args.games) <= plan["games"].keys() or len(args.games) != len(set(args.games)):
        raise ValueError("Supply distinct registered games")
    players = lock["players"]
    if args.task == "verify":
        for filename, pin in players["r29"]["modules"].items():
            assert digest(args.modules / filename) == pin
        sys.path.insert(0, str(args.source))
    for name in args.games:
        case = plan["games"][name]
        assert name == case["game"]
        output = args.registration.parent / "games" / name
        if args.task == "play":
            capture(args, judge, case, players, output)
        else:
            replay_game(args, judge, case, players, output)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True, dest="task")
    for task in ("play", "verify"):
        command = modes.add_parser(task)
        common(command)
        paths(command, "registration")
        command.add_argument("pin")
        command.add_argument("games", nargs="+")
        if task == "play":
            command.add_argument("--scratch", required=True, type=lambda p: Path(p).resolve())
            command.add_argument("--retry-invalid", action="store_true")
        else:
            command.add_argument("--modules", required=True, type=lambda p: Path(p).resolve())
            command.add_argument("--record", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    run(parser.parse_args())
