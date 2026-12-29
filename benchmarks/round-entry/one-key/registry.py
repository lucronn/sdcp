"""Freeze the notebooks, controls, eligible collection, browser and score reader before drawing games."""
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
sys.path.insert(0, str(HERE))
import panel
from panel import digest, read
from regrade import Judge
import sources

RELEASES = {
    "r8": "01ca9ecfa7b0a0e8c197f19bdf9be255220fc292f45e7b919c28e2f35c6c28bc",
    "r389": "34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa",
    "r27": "0a3ab29b535d622ed94acdaca264efacff43e8151bbcf872ff370ec4441bc875",
    "r28": "0d4d64ac29923198f4428d4822140658702c559fffdbfdc9c9f8000b9c96926c",
}
ORDER = ("r8", "r389", "r27", "once", "periodic", "r28")
SECONDS = 60
RULES = ("registry.py", "sources.py", "panel.py", "counter.py", "regrade.py")


def save(path, data):
    with path.open("x") as out:
        print(json.dumps(data, allow_nan=False, indent=2), file=out)


def encoded(data):
    return sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def prepare(books, paths, hosted):
    """Use the hosted player on the clock. Also accept its exact, publicly rebuildable JSON."""
    report = read(hosted)
    assert report["release_notebook"] == RELEASES["r28"] and report["status"] == "COMPLETE"
    assert report["is_private"] and not any(report["enable_" + k] for k in ("gpu", "tpu", "internet"))
    assert report["source_cells"] == 36 and len(report["compiled_helpers_in_output"]) == 8
    if books.exists():
        raise FileExistsError(books)
    books.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=books.parent) as tmp:
        stage = Path(tmp) / "books"
        stage.mkdir()
        for role, pin in RELEASES.items():
            original = paths[role]
            target = stage / f"{role}.ipynb"
            assert digest(original) == pin
            if role != "r28":
                copyfile(original, target)
                continue
            document = read(original)
            for cell in document["cells"]:
                cell["source"] = "".join(cell["source"])
            target.write_bytes(json.dumps(document, separators=(",", ":"), ensure_ascii=False).encode())
            assert digest(target) == report["returned_sha256"]
        for role in panel.CONTROLS:
            (stage / f"{role}.ipynb").write_bytes(panel.control_book(role))
        stage.rename(books)


def freeze(args, judge):
    cases, excluded = panel.inventory(args.cache)
    available = Counter(spec["group"] for name, spec in cases.items() if name not in panel.DEVELOPMENT)
    assert available == {"tap": 20, "hold": 22}
    circuit = run_path(str(args.benchmarks / "independent-circuit/circuit.py"))
    dependencies = (*circuit["READERS"], "independent-circuit/circuit.py", "independent-circuit/grade.py",
                    "submission-output/episode-boundaries/rehearse.py")
    readers = {name: digest(args.benchmarks / name) for name in dependencies}
    identities = {role: judge.identity(args.books / f"{role}.ipynb") for role in ORDER}
    for role in panel.CONTROLS:
        assert identities[role]["notebook"] == sha256(panel.control_book(role)).hexdigest()
    hosted = read(args.hosted)
    assert hosted["release_notebook"] == RELEASES["r28"]
    for role, pin in RELEASES.items():
        expected = hosted["returned_sha256"] if role == "r28" else pin
        assert identities[role]["notebook"] == expected
        assert len(identities[role]["modules"]) == 34
    return dict(releases=RELEASES, players=identities, hosted=digest(args.hosted),
                collection=sources.REVISION, git_files=sources.TREE, bundle=sources.BUNDLE,
                notices={name: digest(args.cache / name) for name in ("LICENSE.txt", "runtime-LICENSE.txt")},
                eligible=encoded(cases), development=list(panel.DEVELOPMENT),
                other_games=dict(sorted(available.items())), excluded=excluded,
                scorer={filename: digest(HERE / filename) for filename in RULES},
                practice=digest(args.source / "practice_notebook.py"), readers=readers,
                sdk=circuit["sdk"](args.kit), page=sha256(panel.PAGE.encode()).hexdigest(),
                base_order=list(ORDER), seconds=SECONDS, fps=20, grid=4, relay_below_ms=200,
                cutoffs=[596, 1196], minimum_consecutive=2,
                targets=dict(scored=4, wins_over_r27=1, losses_to_r27=0, wins_over_periodic=2))


def draw(args, seed, lock):
    cases, _ = panel.inventory(args.cache)
    names = panel.draw(cases, seed)
    games = {}
    for position, name in enumerate(names):
        item = panel.case(name, cases[name], SECONDS)
        item["order"] = list(ORDER[position:] + ORDER[:position])
        games[name] = item
    return dict(freeze=lock, comment=seed, names=names, games=games)


def check(args, judge):
    frozen = args.registration.with_name("freeze.json")
    if digest(args.registration) != args.pin:
        raise ValueError("Registration differs from the public digest")
    registration = read(args.registration)
    if digest(frozen) != registration["freeze"] or read(frozen) != freeze(args, judge):
        raise ValueError("Changed player, SDK, referee or game pool")
    assert registration == draw(args, registration["comment"], registration["freeze"])
    return registration, read(frozen)


def common(parser):
    panel.arguments(parser)
    for name in ("books", "hosted"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="task")
    setup = commands.add_parser("prepare")
    for name in ("books", "hosted", *RELEASES):
        setup.add_argument(name, type=lambda p: Path(p).resolve())
    for task in ("freeze", "draw"):
        cmd = commands.add_parser(task)
        common(cmd)
        cmd.add_argument("directory", type=lambda p: Path(p).resolve())
        if task == "draw":
            cmd.add_argument("lock")
            cmd.add_argument("comment", type=int)
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    if args.task == "prepare":
        prepare(args.books, vars(args), args.hosted)
        return
    args.directory.mkdir(exist_ok=True, parents=True)
    path = args.directory / "freeze.json"
    frozen = freeze(args, Judge(args.benchmarks, args.kit, args.cache))
    if args.task == "freeze":
        save(path, frozen)
    else:
        assert digest(path) == args.lock and read(path) == frozen
        registration = draw(args, args.comment, args.lock)
        path = args.directory / "registration.json"
        save(path, registration)
        print(registration["names"])
    print(path.name, digest(path))


if __name__ == "__main__":
    main()
