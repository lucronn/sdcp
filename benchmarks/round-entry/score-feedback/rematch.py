"""Replay revision 28's six opponents and record the new player under the original clocks."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

PREVIOUS = "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902"


def rematch(args, judge, name, case):
    from evidence import Recordings
    from match import play
    from panel import digest, read
    from registry import save
    from regrade import prefix

    source = args.previous / "games" / name
    baseline = read(source / "result.json")
    assert baseline["registration"] == PREVIOUS and baseline["game"] == name
    assert baseline["archive"]["sha256"] == digest(source / "pictures.tar.xz")
    players = read(args.previous / "freeze.json")["players"]
    archive = Recordings(args.benchmarks)
    folder = args.results / name
    if args.scratch:
        failures = []
        identity = judge.identity(args.books / "r29.ipynb")
        live, _ = play(args, judge, case, "r29", identity, failures)
        if not folder.exists():
            with TemporaryDirectory(dir=args.results) as stage:
                target = Path(stage) / name
                target.mkdir()
                info = archive.pack({"r29": live}, target / "pictures.tar.xz")
                save(target / "capture.json", dict(archive=info, player=identity, invalid=failures))
                target.rename(folder)
        saved = read(folder / "capture.json")
        assert saved["player"] == identity and saved["invalid"] == failures

    saved = read(folder / "capture.json")
    assert saved["player"] == judge.identity(args.notebook)
    assert saved["archive"]["sha256"] == digest(folder / "pictures.tar.xz")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        assert archive.restore(folder / "pictures.tar.xz", ["r29"], root) == saved["archive"]["pictures"]
        trial = judge.measure(root / "r29", case, "r29", saved["player"])
        if args.scratch:
            assert trial == judge.measure(live, case, "r29", identity)
        assert archive.restore(source / "pictures.tar.xz", case["order"], root) == baseline["archive"]["pictures"]
        pairs = {}
        for role in case["order"]:
            original = judge.measure(root / role, case, role, players[role])
            assert original[0] == baseline["players"][role]
            pairs[role] = prefix(original, trial)
    result = dict(game=name, previous=digest(source / "result.json"), capture=digest(folder / "capture.json"),
                  player=trial[0], comparisons=pairs)
    path = folder / "result.json"
    if args.scratch and not path.exists():
        save(path, result)
    assert read(path) == result
    print(name, trial[0]["scores"]["60"]["points"], pairs["r28"], flush=True)


def main(args):
    from panel import case, digest, inventory, read
    from regrade import Judge

    args.previous = args.benchmarks / "round-entry/one-key"
    source = args.previous / "registration.json"
    assert digest(source) == PREVIOUS
    original = read(source)
    assert original["freeze"] == digest(args.previous / "freeze.json")
    cases, _ = inventory(args.cache)
    judge = Judge(args.benchmarks, args.kit, args.cache)
    if args.scratch:
        args.results.mkdir(exist_ok=True, parents=True)
    if not set(args.games) <= set(original["names"]):
        raise ValueError("Use only revision 28's six games")
    with TemporaryDirectory() as tmp:
        args.books = Path(tmp)
        copyfile(args.notebook, args.books / "r29.ipynb")
        for name in args.games or original["names"]:
            item = original["games"][name]
            assert item == dict(case(name, cases[name], 60), order=item["order"])
            rematch(args, judge, name, item)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "source", "cache", "notebook", "results"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    parser.add_argument("games", nargs="*")
    parser.add_argument("--scratch", type=lambda p: Path(p).resolve(), help="Capture new live trials here")
    parser.add_argument("--retry-invalid", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    sys.path.insert(0, str(args.benchmarks / "round-entry/one-key"))
    main(args)
