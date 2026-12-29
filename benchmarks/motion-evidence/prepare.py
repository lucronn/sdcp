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
PRIOR = "4b2500b4b6a30f5c89f956921f263151af1f827af674f31149e9e50fc747e203"
GROUPS = {
    "rematch": ("amber", "indigo", "silver", "teal"),
    "transfer": ("copper", "jade", "onyx", "rose"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prepare(group, benchmarks, build, out):
    base = benchmarks / "motion-roles"
    assert digest(base / "prepare.py") == "1fca210fec9899229e7e69db95e16840a202eeb867fe29374e6d538ceaf2fd27"
    assert digest(base / "evaluation.patch") == "1be7761bf0d5690fb669e388f4ec20da1d885a97a90a90b79c164aa2187cfbc2"
    assert digest(base / "build.json") == "115e18f133564afb0722bd9025968bbecfc5b64df6d34c35fa667e5ad12ea55a"
    assert digest(base / "selection.json") == PRIOR
    selected = read(base / "selection.json")
    assert selected["local_player"] == read(build)["parent"] == PARENT
    install = run_path(str(base / "prepare.py"))["prepare"]
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as scratch:
        dest = Path(scratch) / "comparison"
        install("transfer", benchmarks, base / "build.json", dest)
        run(["git", "apply", "--whitespace=error", HERE / "evaluation.patch"], cwd=dest, check=True)
        if group == "transfer":
            rmtree(dest / "games")
            copytree(HERE / "games", dest / "games")
        series = dict(set=group, notebook=read(build)["notebook"], build=digest(build))
        (dest / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        driver = run_path(str(dest / "circuit.py"))
        assert driver["PLAYERS"] == dict(parent=PARENT, trial=series["notebook"])
        assert driver["GROUPS"] == GROUPS
        cases = {game: driver["case_for"](game) for game in driver["GAMES"]}
        if group == "rematch":
            prior = base / "transfer/registration.json"
            assert digest(prior) == selected["comparisons"]["transfer"]["registration"]
            assert read(prior)["cases"] == cases
        dest.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=GROUPS)
    for name in ("benchmark", "build", "out"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated:
        cli.error("Use python -I -B with assertions enabled")
    prepare(args.group, args.benchmark, args.build, args.out)
