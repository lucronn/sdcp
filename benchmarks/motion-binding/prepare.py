"""Prepare two four-game comparisons using the verified motion runner."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree, rmtree
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PARENT = "34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa"
PRIOR = "008c12ec5c543e560e09f5e4263981389e186d58343e6dced7fcb154c4f85f8b"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prepare(group, benchmarks, build, out):
    base = benchmarks / "motion-controls"
    assert digest(base / "prepare.py") == "a37b8774ab01e1612cef3bbd058a8868eeb259c66b44114be24e4e316dc253bd"
    assert digest(base / "evaluation.patch") == "8e44e04080dbf21f17bc079711f01d089526cc9a782c04cef759c0518e5a6919"
    assert digest(base / "build.json") == "4c51d7b041efbb69f1ac98695b7ddddcb0e16d0a4607cca1fa34382f97293343"
    assert digest(base / "selection.json") == PRIOR
    selected = read(base / "selection.json")
    assert selected["local_player"] == read(build)["parent"] == PARENT
    install = run_path(str(base / "prepare.py"))["prepare"]
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as scratch:
        dest = Path(scratch) / "comparison"
        install("motion", benchmarks, base / "build.json", dest, None)
        run(["git", "apply", "--whitespace=error", HERE / "evaluation.patch"], cwd=dest, check=True)
        if group == "transfer":
            rmtree(dest / "games")
            copytree(HERE / "games", dest / "games")
        series = dict(set=group, notebook=read(build)["notebook"], build=digest(build))
        (dest / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        driver = run_path(str(dest / "circuit.py"))
        assert driver["PLAYERS"] == dict(parent=PARENT, trial=series["notebook"])
        cases = {game: driver["case_for"](game) for game in driver["GAMES"]}
        if group == "rematch":
            prior = base / "motion/registration.json"
            assert digest(prior) == selected["comparisons"]["motion"]["registration"]
            assert read(prior)["cases"] == cases
        dest.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=["rematch", "transfer"])
    for name in ("benchmark", "build", "out"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated:
        cli.error("Use python -I -B with assertions enabled")
    prepare(args.group, args.benchmark, args.build, args.out)
