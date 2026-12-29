"""Stage Parcel Dash or four new roads with the verified #395 comparison runner."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile, copytree, ignore_patterns, rmtree
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
RANKED = "34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa"
PARENT = "925a276dfa56866262261966720ffab6fee5cbf7d81fff25771e3a545979df10"
GROUPS = {
    "rematch": ("cross",),
    "transfer": ("birch", "dune", "kite", "rush"),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def previous_runs(original, dest):
    """Reuse the same verified observations for the post-test comparison."""
    plan = read(original / "registration.json")
    assert plan["books"] == dict(parent=RANKED, trial="b101fd85f59724d788b992726e6285481234cca351258cf45b3229aa3e1de46a")
    assert plan["series"]["set"] == "transfer"
    assert digest(original / "controls.json") == plan["controls"]
    copyfile(original / "controls.json", dest / "controls.json")
    for name in GROUPS["transfer"]:
        for role in ("proof", "parent"):
            folder = Path("pairs") / f"{name}-{role}"
            copytree(original / folder, dest / folder, ignore=ignore_patterns("notebook", "opening"))


def prepare(group, benchmarks, build, out, original=None):
    base = benchmarks / "target-roles"
    assert digest(base / "prepare.py") == "f3c7b3bac8e4e6c93c65e49835d22c3073afaac02539fdb919998dcc8f13c3b2"
    assert digest(base / "evaluation.patch") == "420ec22063f312ff4a1d228e9d156f6d25d905d5eabbcd62eb530979aa2a7525"
    assert digest(base / "build.json") == "9cb6ac7f39532acbb8a59cc05886b160067e85a1d5f66f0b42753647ee4d28f9"
    candidate = read(build)
    if "route_patch" in candidate:
        if original is None or group != "transfer":
            raise ValueError("The repair needs the original four games and --original")
        assert digest(HERE / "route.patch") == candidate["route_patch"]
    elif original is not None:
        raise ValueError("Only the post-test comparison uses earlier recordings")
    assert candidate["parent"] == PARENT and read(base / "build.json")["parent"] == RANKED
    install = run_path(str(base / "prepare.py"))["prepare"]
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as scratch:
        dest = Path(scratch) / "comparison"
        install("transfer", benchmarks, base / "build.json", dest)
        run(["git", "apply", "--whitespace=error", HERE / "evaluation.patch"], cwd=dest, check=True)
        if original is not None:
            run(["git", "apply", "--whitespace=error", HERE / "rematch.patch"], cwd=dest, check=True)
            previous_runs(original, dest)
        games = dest / "games"
        rmtree(games)
        games.mkdir()
        source = benchmarks / "independent-circuit/games" if group == "rematch" else HERE / "games"
        for name in GROUPS[group]:
            for suffix in (".html", ".json"):
                copyfile(source / (name + suffix), games / (name + suffix))
        series = dict(set=group, notebook=candidate["notebook"], build=digest(build))
        (dest / "series.json").write_text(json.dumps(series, indent=2) + "\n")
        driver = run_path(str(dest / "circuit.py"))
        assert driver["PLAYERS"] == dict(parent=RANKED, trial=series["notebook"])
        assert driver["GROUPS"] == GROUPS
        cases = {game: driver["case_for"](game) for game in driver["GAMES"]}
        if group == "rematch":
            prior = benchmarks / "first-moves/known/registration.json"
            assert digest(prior) == "4af64a85330ff02d16e05e6c5fd0c788ea4205c0094304be487788af074d657e"
            assert cases["cross"] == read(prior)["cases"]["cross"]
        dest.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=GROUPS)
    for name in ("benchmark", "build", "out"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    cli.add_argument("--original", type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(args.group, args.benchmark, args.build, args.out, args.original)
