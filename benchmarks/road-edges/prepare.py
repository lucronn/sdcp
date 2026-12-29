"""Stage the three comparisons with the published road runner and score reader."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
builder = run_path(str(HERE / "build.py"))
digest, read = builder["digest"], builder["read"]
PRIOR = "ae9d92f014725a45d45298d6151d40d4ee11f7eb68fdf280092f2f0a8f42745e"
MODES = {"known": "rematch", "retry": "transfer", "fresh": "transfer"}


def prepare(group, benchmarks, build, out, source=None):
    assert (group == "retry") == (source is not None)
    prior = benchmarks / "curb-detection"
    old = prior / "followup/build.json"
    assert digest(old) == builder["PARENT"]
    current = read(build)
    assert current["parent"] == read(old)["notebook"]
    assert current["patches"] == {name: digest(HERE / name) for name in ("route.patch", "edge.patch")}
    assert digest(prior / "prepare.py") == "59979c83f75326599b896760f956a7c1151792087a727c6832e659fe629525a5"
    assert digest(prior / "build.py") == "488acb642c2a03f818d8af79ff00e3dd57088cda8e91cd1a300257535c422b06"
    previous = run_path(str(prior / "prepare.py"))
    base = previous["runners"](benchmarks)
    mode = MODES[group]
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        folder = Path(temp) / "comparison"
        base["prepare"](mode, benchmarks, benchmarks / "road-crossing/build.json", folder)
        if mode == "transfer":
            games = prior / "next-games" if source else HERE / "games"
            for name in base["GROUPS"][mode]:
                for suffix in (".html", ".json"):
                    copyfile(games / (name + suffix), folder / "games" / (name + suffix))
        if source:
            prior_cases = previous["reuse"](source, folder, benchmarks, PRIOR)
        series = dict(set=mode, notebook=current["notebook"], build=digest(build))
        (folder / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        runner = run_path(str(folder / "circuit.py"))
        assert runner["PLAYERS"] == dict(parent=base["RANKED"], trial=current["notebook"])
        cases = {name: runner["case_for"](name) for name in runner["GAMES"]}
        if source:
            assert prior_cases == cases
        if group == "fresh":
            older = benchmarks / "unseen-roads"
            past = (prior / "games", prior / "next-games", older / "games", older / "fresh-games",
                    benchmarks / "road-crossing/games")
            used = {digest(path) for directory in past for path in directory.glob("*.html")}
            assert len({case["html"] for case in cases.values()} - used) == 4
        folder.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=MODES)
    for field in ("benchmarks", "build", "out"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    cli.add_argument("--source", type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(**vars(args))
