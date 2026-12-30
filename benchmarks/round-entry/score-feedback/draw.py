"""Freeze the player and the draw after excluding every previously played game."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CANDIDATE = run_path(str(HERE / "qualify.py"))["CANDIDATE"]
ORDER = ("r8", "r389", "r28", "once", "periodic", "r29")
TARGETS = dict(scored=4, wins_over_r28=1, losses_to_r28=0, wins_over_periodic=2)


def inputs(args):
    from panel import digest, read
    from rematch import PREVIOUS

    prior = args.benchmarks / "round-entry/one-key"
    assert digest(prior / "registration.json") == PREVIOUS
    registration = read(prior / "registration.json")
    assert registration["freeze"] == digest(prior / "freeze.json")
    frozen = read(prior / "freeze.json")
    return prior, registration, frozen


def prepare(args):
    from panel import digest, read

    _, _, previous = inputs(args)
    hosted = read(args.hosted)
    assert hosted["release_notebook"] == CANDIDATE == digest(args.notebook)
    if args.books.exists():
        raise FileExistsError(args.books)
    args.books.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.books.parent) as tmp:
        stage = Path(tmp) / "books"
        stage.mkdir()
        for role in ORDER[:-1]:
            name = role + ".ipynb"
            copyfile(args.original / name, stage / name)
            assert digest(stage / name) == previous["players"][role]["notebook"]
        book = read(args.notebook)
        for cell in book["cells"]:
            cell["source"] = "".join(cell["source"])
        target = stage / "r29.ipynb"
        target.write_bytes(json.dumps(book, separators=(",", ":"), ensure_ascii=False).encode())
        assert digest(target) == hosted["returned_sha256"]
        stage.rename(args.books)


def freeze(args, judge):
    from panel import DEVELOPMENT, inventory, digest, read, PAGE
    from registry import encoded
    from rematch import PREVIOUS

    prior, first, original = inputs(args)
    cases, rejected = inventory(args.cache)
    assert encoded(cases) == original["eligible"] and rejected == original["excluded"]
    assert list(DEVELOPMENT) == original["development"]
    used = set(DEVELOPMENT).union(first["names"])
    pool = {n: case for n, case in cases.items() if n not in used}
    groups = Counter(row["group"] for row in pool.values())
    assert groups == {"tap": 17, "hold": 19} and len(used) == 12
    for folder, group in ((prior, "scorer"), (args.benchmarks, "readers"), (args.cache, "notices")):
        assert all(digest(folder / name) == pin for name, pin in original[group].items())
    assert original["bundle"] == digest(args.cache / "bundle.js")
    assert sha256(PAGE.encode()).hexdigest() == original["page"]
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    assert circuit["sdk"](args.kit) == original["sdk"]
    assert digest(args.source / "practice_notebook.py") == original["practice"]
    players = {role: judge.identity(args.books / f"{role}.ipynb") for role in ORDER}
    for role in ORDER[:-1]:
        assert original["players"][role] == players[role]
    host = read(args.hosted)
    assert host["release_notebook"] == CANDIDATE and host["returned_sha256"] == players["r29"]["notebook"]
    assert host["is_private"] and host["status"] == "COMPLETE" and host["source_cells"] == 36
    assert not any(host["enable_" + k] for k in ("internet", "gpu", "tpu"))
    assert players["r29"]["modules"] == read(args.hosted.with_name("files.json"))
    sources = ("draw.py", "contest.py", "results.py", "trace_play.py", "readings.py", "rematch.py",
               "repeat.py", "ablation.py", "build.py", "qualify.py", "feedback.patch")
    libraries = ("evidence.py", "match.py", "verify.py")
    return dict(previous=PREVIOUS, prior_lock=first["freeze"], omitted=sorted(used),
                remaining=dict(sorted(groups.items())), pool=encoded(pool),
                code={name: digest(HERE / name) for name in sources},
                reuse={name: digest(prior / name) for name in libraries},
                host=digest(args.hosted), release=CANDIDATE, players=players,
                sdk=original["sdk"], bundle=original["bundle"], order=list(ORDER),
                seconds=60, fps=20, grid=4, cutoffs=[596, 1196], deadline_ms=200,
                minimum_consecutive=2, targets=TARGETS)


def draw(args, seed, signature):
    from panel import case, inventory
    from registry import encoded

    if type(seed) is not int or seed <= 0:
        raise ValueError("Supply the public freeze comment number")
    all_games, _ = inventory(args.cache)
    pool = {n: v for n, v in all_games.items() if n not in signature["omitted"]}
    assert encoded(pool) == signature["pool"]
    selected = []
    for group in ("tap", "hold"):
        candidates = [name for name, details in pool.items() if details["group"] == group]
        ordered = sorted(candidates, key=lambda name: sha256(f"{seed}:{name}".encode()).digest())
        selected.append(ordered[:3])
    names = [name for pair in zip(*selected, strict=True) for name in pair]
    assert len(set(names)) == 6
    games = {}
    for index, name in enumerate(names):
        item = case(name, pool[name], signature["seconds"])
        item["order"] = list(ORDER[index:] + ORDER[:index])
        games[name] = item
    return dict(freeze=args.lock, comment=seed, names=names, games=games)


def checked(args, judge):
    from panel import digest, read

    assert digest(args.registration) == args.pin
    plan = read(args.registration)
    path = args.registration.with_name("freeze.json")
    args.lock = plan["freeze"]
    assert digest(path) == args.lock
    frozen = read(path)
    assert freeze(args, judge) == frozen
    assert draw(args, plan["comment"], frozen) == plan
    return plan, frozen


def paths(parser, *names):
    for field in names:
        parser.add_argument(field, type=lambda p: Path(p).resolve())


def common(parser):
    paths(parser, "benchmarks", "kit", "source", "cache", "books", "hosted")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True, dest="task")
    paths(modes.add_parser("prepare"), "benchmarks", "original", "notebook", "hosted", "books")
    for task in ("freeze", "draw"):
        command = modes.add_parser(task)
        common(command)
        paths(command, "output")
        if task == "draw":
            command.add_argument("lock")
            command.add_argument("comment", type=int)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    sys.path[:0] = [str(HERE), str(args.benchmarks / "round-entry/one-key")]
    if args.task == "prepare":
        prepare(args)
    else:
        from panel import digest, read
        from registry import save
        from regrade import Judge

        args.output.mkdir(parents=True, exist_ok=True)
        path = args.output / "freeze.json"
        signature = freeze(args, Judge(args.benchmarks, args.kit, args.cache))
        if args.task == "freeze":
            save(path, signature)
        else:
            assert digest(path) == args.lock and read(path) == signature
            plan = draw(args, args.comment, signature)
            path = args.output / "registration.json"
            save(path, plan)
            print(plan["names"])
        print(path.name, digest(path))
