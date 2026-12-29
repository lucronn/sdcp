"""Rebuild the recorder and optionally regrade #388 before restoring its controls."""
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
REGISTRATION = {
    "known": "ade73cd42368dc50f780656b9b7bfd7be778fb3d1240b4e86539eb71352961c6",
    "fresh": "d9d6547278cbfba2c0e6429f5bedd6c4355be5d30e9a0c4141027501d10e4088",
}
RESULTS = {
    "known": "719b05a003fcffa2bb93ecad50c4140e7250600c2b58d9091c3dde48c5923007",
    "fresh": "b0a61f5c7edf0e05ea3269daeec6c314aaefa8d1f925f0ed33ca2f01ead4d7c2",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prior_inputs(install, base, group, benchmark, kit, temp, dest):
    """Run the earlier judge, reusing only the recorded proofs and #385 decisions."""
    folder = base / group
    pin = REGISTRATION[group]
    assert digest(folder / "registration.json") == pin
    assert digest(folder / "results.json") == RESULTS[group]
    prior = temp / "prior"
    install(benchmark / "independent-circuit", base / "build.json", group, prior)
    for name in ("registration.json", "controls.json"):
        copyfile(folder / name, prior / name)
    python = [sys.executable, "-I", "-B"]
    run([*python, prior / "archive.py", "unpack", folder / "cameras", prior], check=True)
    run([*python, prior / "grade.py", prior, benchmark, kit, prior / "results.json",
         "--registration", pin], check=True)
    assert digest(prior / "results.json") == RESULTS[group]
    driver = run_path(str(dest / "circuit.py"))
    plan = read(prior / "registration.json")
    assert plan["books"]["parent"] == driver["PLAYERS"]["parent"]
    pairs = dest / "pairs"
    pairs.mkdir()
    for game in driver["GAMES"]:
        assert driver["case_for"](game) == plan["cases"][game]
        for role in ("proof", "parent"):
            item = f"{game}-{role}"
            (prior / "pairs" / item).rename(pairs / item)


def prepare(group, benchmark, build, out, kit):
    base = benchmark / "visible-controls"
    assert digest(base / "prepare.py") == "7e7989fed305515551280d494ae40688c26e9b63a94245c25a572c75d8fe0f45"
    assert digest(base / "evaluation.patch") == "5c20db72d42740b42000d28693d195a9d728ed55a26a744978f0620f131f13e8"
    install = run_path(str(base / "prepare.py"))["install"]
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as scratch:
        temp = Path(scratch)
        dest = temp / "player"
        original = "fresh" if group == "unseen" else group
        install(benchmark / "independent-circuit", build, original, dest)
        run(["git", "apply", "--whitespace=error", HERE / "evaluation.patch"], cwd=dest, check=True)
        if group == "unseen":
            rmtree(dest / "games")
            copytree(HERE / "games", dest / "games")
            series = dest / "series.json"
            series.write_text(json.dumps(dict(read(series), set=group), indent=2) + "\n")
        if kit:
            prior_inputs(install, base, group, benchmark, kit, temp, dest)
        driver = run_path(str(dest / "circuit.py"))
        assert driver["SERIES"]["set"] == group
        for name in driver["GAMES"]:
            driver["case_for"](name)
        dest.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=["known", "fresh", "unseen"])
    for name in ("benchmark", "build", "out"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    cli.add_argument("--with-parent", metavar="KIT", type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or (args.group == "unseen" and args.with_parent):
        cli.error("Use python -I -B. Only the old groups have parent recordings.")
    prepare(args.group, args.benchmark, args.build, args.out, args.with_parent)
