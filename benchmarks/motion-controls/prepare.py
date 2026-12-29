"""Restore and regrade #389, then prepare one of four matched series."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree, rmtree
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PARENT = "34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa"
PRIOR = "61db6ab25821cb5354685dd0e5af0ec62aa2cd2ec26d856924f2403108700a4a"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prior_inputs(group, base, benchmarks, kit, dest):
    """Regrade the complete pair before keeping the prior winner and opening."""
    pin = read(base / "selection.json")["comparisons"][group]
    assert digest(base / group / "registration.json") == pin["registration"]
    for name in ("controls.json", "registration.json"):
        copyfile(base / group / name, dest / name)
    python = [sys.executable, "-I", "-B"]
    run([*python, dest / "archive.py", "unpack", base / group / "cameras", dest], check=True)
    run([*python, dest / "grade.py", dest, benchmarks, kit, dest / "results.json",
         "--registration", pin["registration"]], check=True)
    assert digest(dest / "results.json") == digest(base / group / "results.json") == pin["results"]
    registration = read(dest / "registration.json")
    assert registration["books"]["trial"] == PARENT
    pairs = dest / "pairs"
    for name in registration["cases"]:
        rmtree(pairs / (name + "-parent"))
        (pairs / (name + "-trial")).rename(pairs / (name + "-parent"))
    for name in ("controls.json", "registration.json", "results.json"):
        (dest / name).unlink()
    return registration["cases"]


def prepare(group, benchmarks, build, out, kit):
    base = benchmarks / "first-moves"
    assert digest(base / "prepare.py") == "9db62a07827ae859a04a9ce56e3b700ddb9fea1d0c256c35ec523b61f5083a5a"
    assert digest(base / "evaluation.patch") == "250ca8aea08c275711da350d2a78b647310fc426a09a0201e72562ca6870be80"
    assert digest(base / "selection.json") == PRIOR
    assert read(base / "selection.json")["local_player"] == read(build)["parent"] == PARENT
    assert digest(base / "build.json") == "e0ca09557c9f9151e8c2ca8af3a679f962fa1a429645a353982195d09cba7686"
    install = run_path(str(base / "prepare.py"))["prepare"]
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as scratch:
        dest = Path(scratch) / "comparison"
        original = "unseen" if group == "motion" else group
        restore = kit if group in ("known", "fresh") else None
        install(original, benchmarks, base / "build.json", dest, restore)
        prior = prior_inputs(group, base, benchmarks, kit, dest) if kit else None
        run(["git", "apply", "--whitespace=error", HERE / "evaluation.patch"], cwd=dest, check=True)
        if group == "motion":
            rmtree(dest / "games")
            copytree(HERE / "games", dest / "games")
        series = dict(set=group, notebook=read(build)["notebook"], build=digest(build))
        (dest / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        driver = run_path(str(dest / "circuit.py"))
        assert driver["PLAYERS"] == dict(parent=PARENT, trial=series["notebook"])
        cases = {game: driver["case_for"](game) for game in driver["GAMES"]}
        if prior is not None:
            assert prior == cases
        dest.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=["known", "fresh", "unseen", "motion"])
    for name in ("benchmark", "build", "out"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    cli.add_argument("--with-parent", metavar="KIT", type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or (args.group == "motion" and args.with_parent):
        cli.error("Use python -I -B. Only the old groups have parent recordings.")
    prepare(args.group, args.benchmark, args.build, args.out, args.with_parent)
