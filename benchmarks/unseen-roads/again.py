"""Prepare repeats from the saved baseline or a third unseen set with the new build."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
first = run_path(str(HERE / "prepare.py"))
digest, read = first["digest"], first["read"]
PLAYER = "ee8983ab5844b01fcfd31b0ec8d7f96e6869a1ddae9809e18319f842871b2397"
REPEATS = {
    "known": "51896234ddaa73ab1599dfa297c4e92e6dcf790db61c48dae2d53f3e4d1080a7",
    "prior": "d965df84de3bd9f05f02534448ed9d0ab2f898cf6e09aa871d187380e2df05ab",
    "repeat": "8b54e58385c34db2cbbf91ed8467875ce24cf3120c867cc2e1d4fe9a4c9a4b3d",
}


def reuse(group, earlier, source, folder):
    assert digest(source / "registration.json") == REPEATS[group]
    plan = read(source / "registration.json")
    assert digest(source / "controls.json") == plan["controls"]
    copyfile(source / "controls.json", folder / "controls.json")
    patch = earlier / "rematch.patch"
    assert digest(patch) == "9bd47a3953712c8e659bb31eec01b3df19ee4b475a9455ea9949b0b713fc7b51"
    run(["git", "apply", "--whitespace=error", patch], cwd=folder, check=True)
    for name in plan["cases"]:
        for role in ("proof", "parent"):
            path = Path("pairs") / f"{name}-{role}"
            copytree(source / path, folder / path, ignore=ignore_patterns("notebook", "opening"))
    return plan["cases"]


def prepare(group, benchmarks, build, out, source=None):
    assert (group in REPEATS) == (source is not None)
    receipt = read(build)
    assert receipt["parent"] == first["TRIAL"] and receipt["notebook"] == PLAYER
    assert all(digest(HERE / file) == pin for file, pin in receipt["patches"].items())
    earlier = benchmarks / "road-crossing"
    assert digest(earlier / "prepare.py") == first["PREPARE"]
    base = run_path(str(earlier / "prepare.py"))
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        folder = Path(temp) / "comparison"
        mode = "rematch" if group == "known" else "transfer"
        base["prepare"](mode, benchmarks, earlier / "build.json", folder)
        if group in ("repeat", "fresh"):
            games = HERE / ("games" if group == "repeat" else "fresh-games")
            for name in base["GROUPS"][mode]:
                for suffix in (".html", ".json"):
                    copyfile(games / (name + suffix), folder / "games" / (name + suffix))
        if source is not None:
            cases = reuse(group, earlier, source, folder)
        series = dict(set=mode, notebook=PLAYER, build=digest(build))
        (folder / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        runner = run_path(str(folder / "circuit.py"))
        assert runner["PLAYERS"] == dict(parent=base["RANKED"], trial=PLAYER)
        current = {name: runner["case_for"](name) for name in runner["GAMES"]}
        if source is not None:
            assert current == cases
        else:
            old = {digest(path) for path in (HERE / "games").glob("*.html")}
            old.update(digest(path) for path in (earlier / "games").glob("*.html"))
            assert len({case["html"] for case in current.values()} - old) == 4
        folder.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=[*REPEATS, "fresh"])
    for field in ("benchmarks", "build", "out"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--source", type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(**vars(args))
