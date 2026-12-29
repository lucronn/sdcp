"""Prepare the known road, last four repeats or the independent test with the original judge."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import json
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
builder = run_path(str(HERE / "build.py"))
digest, read = builder["digest"], builder["read"]
LAST_TEST = "c47fefa937fee613bdbcca649850c842913f860b87786522e9e1be5ef0b6374c"
FOURTH_TEST = "4792ac54cfc982dd116c8c5073ce07ce88fd36fd58185516f540f56553417ea6"
MODES = {"known": "rematch", "retry": "transfer", "fresh": "transfer"}


def runners(benchmarks):
    path = benchmarks / "road-crossing/prepare.py"
    assert digest(path) == "147bcbe055a90836d7eefc4e34f8c17f58541d8a7bef598cd7276e653cda23d2"
    return run_path(str(path))


def reuse(source, folder, benchmarks, registration):
    assert digest(source / "registration.json") == registration
    plan = read(source / "registration.json")
    assert digest(source / "controls.json") == plan["controls"]
    patch = benchmarks / "road-crossing/rematch.patch"
    assert digest(patch) == "9bd47a3953712c8e659bb31eec01b3df19ee4b475a9455ea9949b0b713fc7b51"
    run(["git", "apply", "--whitespace=error", patch], cwd=folder, check=True)
    copyfile(source / "controls.json", folder / "controls.json")
    for name in plan["cases"]:
        for role in ("proof", "parent"):
            path = Path("pairs") / f"{name}-{role}"
            copytree(source / path, folder / path, ignore=ignore_patterns("notebook", "opening"))
    return plan["cases"]


def prepare(group, benchmarks, build, out, source=None):
    assert (group == "retry") == (source is not None)
    previous = benchmarks / "unseen-roads"
    parent = previous / "repair/build.json"
    assert digest(parent) == builder["PARENT"]
    receipt = read(build)
    assert receipt["parent"] == read(parent)["notebook"]
    assert all(digest(HERE / name) == pin for name, pin in receipt["patches"].items())
    base = runners(benchmarks)
    followup = "grammar.patch" in receipt["patches"]
    mode = MODES[group]
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        folder = Path(temp) / "comparison"
        base["prepare"](mode, benchmarks, benchmarks / "road-crossing/build.json", folder)
        if mode == "transfer":
            if source:
                files = HERE / "games" if followup else previous / "fresh-games"
            else:
                files = HERE / "next-games" if followup else HERE / "games"
            for name in base["GROUPS"][mode]:
                for suffix in (".html", ".json"):
                    copyfile(files / (name + suffix), folder / "games" / (name + suffix))
        if source:
            prior = reuse(source, folder, benchmarks, FOURTH_TEST if followup else LAST_TEST)
        series = dict(set=mode, notebook=receipt["notebook"], build=digest(build))
        (folder / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        runner = run_path(str(folder / "circuit.py"))
        assert runner["PLAYERS"] == dict(parent=base["RANKED"], trial=receipt["notebook"])
        cases = {name: runner["case_for"](name) for name in runner["GAMES"]}
        if group == "retry":
            assert prior == cases
        if group == "fresh":
            old = (previous / "games", previous / "fresh-games", benchmarks / "road-crossing/games")
            if followup:
                old += (HERE / "games",)
            used = {digest(path) for directory in old for path in directory.glob("*.html")}
            assert len({case["html"] for case in cases.values()} - used) == 4
        folder.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=MODES)
    for field in ("benchmarks", "build", "out"):
        cli.add_argument(field, type=lambda name: Path(name).resolve())
    cli.add_argument("--source", type=lambda name: Path(name).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(**vars(args))
