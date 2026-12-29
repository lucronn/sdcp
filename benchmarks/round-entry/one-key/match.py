"""Run all six participants live, in registered order, and retain the first valid recording."""
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evidence import Recordings
import panel
from panel import digest, read
from regrade import Judge, prefix
import registry


def diagnostic(role, trial, folder, log, exc, judge):
    """Keep failed runs and logs locally. Publish counts and digests without machine paths."""
    trace = folder / "turns.jsonl"
    present = [f for f in judge.board["FILES"] if (folder / f).is_file()]
    row = dict(role=role, attempt=trial, reason=type(exc).__name__,
               turns=len(trace.read_bytes().splitlines()) if trace.is_file() else 0,
               records={f: digest(folder / f) for f in present})
    if log.is_file():
        row["log"] = digest(log)
    if "practice.json" in present:
        practice = read(folder / "practice.json")
        row["clock"] = {key: practice[key] for key in ("game_s", "steps", "agent_errors", "dropped",
                                                       "refused", "missed_reply_clocks", "decision_grid")}
    return row


def play(args, judge, case, role, player, failures):
    root = args.scratch / case["game"] / role
    root.mkdir(parents=True, exist_ok=True)
    book = args.books / f"{role}.ipynb"
    assert digest(book) == player["notebook"]
    trial = 1
    while True:
        log = root / f"{trial}.log"
        folder = root / str(trial)
        new = not (folder.exists() or log.exists())
        if new:
            if trial > 1 and not args.retry_invalid:
                raise RuntimeError(f"Review {root} before repeating a failed capture")
            print("start", case["game"], role, trial, flush=True)
            with log.open("x") as output:
                panel.play(args, case, book, folder, output)
        try:
            judge.installed(folder / "notebook", player)
            result = judge.measure(folder, case, role, player)
        except (AssertionError, ValueError, FileNotFoundError, KeyError, OSError) as exc:
            entry = diagnostic(role, trial, folder, log, exc, judge)
            failures.append(entry)
            print("invalid", entry, flush=True)
            if new:
                raise
            trial += 1
            continue
        if (root / str(trial + 1)).exists() or (root / f"{trial + 1}.log").exists():
            raise ValueError("More attempts after the first valid recording")
        card = result[0]
        print("verified", case["game"], role, card["scores"]["60"]["points"], card["relay_ms"], flush=True)
        return folder, result


def compare(results):
    assert set(results) == set(registry.ORDER)
    pairs = {}
    for a, b in combinations(registry.ORDER, 2):
        pairs[f"{a}-{b}"] = prefix(results[a], results[b])
    return dict(players={k: results[k][0] for k in registry.ORDER}, comparisons=pairs)


def run_game(args, judge, plan, frozen, name):
    case = plan["games"][name]
    output = args.registration.parent / "games" / name
    failures, folders, results = [], {}, {}
    for role in case["order"]:
        folders[role], results[role] = play(args, judge, case, role, frozen["players"][role], failures)
    result = dict(registration=args.pin, game=name, order=case["order"], invalid=failures, **compare(results))
    archive = output / "pictures.tar.xz"
    if output.exists():
        saved = read(output / "result.json")
        assert digest(archive) == saved["archive"]["sha256"]
        assert dict(result, archive=saved["archive"]) == saved
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        result["archive"] = Recordings(args.benchmarks).pack(folders, stage / archive.name)
        registry.save(stage / "result.json", result)
        stage.rename(output)
    print(name, "complete", result["archive"], flush=True)


def arguments(parser):
    registry.common(parser)
    parser.add_argument("registration", type=lambda path: Path(path).resolve())
    parser.add_argument("pin")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    arguments(parser)
    parser.add_argument("scratch", type=lambda path: Path(path).resolve())
    parser.add_argument("games", nargs="+")
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    judge = Judge(args.benchmarks, args.kit, args.cache)
    registered, frozen = registry.check(args, judge)
    if not set(args.games) <= registered["games"].keys() or len(args.games) != len(set(args.games)):
        raise ValueError("Pass distinct registered game names")
    for name in args.games:
        run_game(args, judge, registered, frozen, name)
