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
PRIOR = "2c9c25307fe487e4a939c6c12524bed8de7f110374042b30f31b6e168fac1bbe"
GROUPS = {
    "rematch": ("copper", "jade", "onyx", "rose"),
    "transfer": ("iris", "ochre", "pearl", "plum"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prepare(group, benchmarks, build, out):
    base = benchmarks / "motion-evidence"
    assert digest(base / "prepare.py") == "5753af05d592cc5ab3b655dc551d2506c65ef418640fe70cb289ad353ae9a585"
    assert digest(base / "evaluation.patch") == "40e3faf1a8f0df41c0fa8c2f10f1093f90800b9ec36811efb9b2c5848628bce4"
    assert digest(base / "build.json") == "330a842a14ac4db40e57943f9f2dd793e172d859bfd0f05316708b241070fb29"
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
