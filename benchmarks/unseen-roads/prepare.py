"""Run the published road comparison with the corrected notebook and four fresh games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
TRIAL = "83d611451a3ca3c2bf31a3060a113caf72aea854decd316bd48c6fb653cb3d6f"
BUILD = "fa20e387955cfad7b0968a88fe1386319816c43fbccb7a293c07f17fdf01259d"
PREPARE = "147bcbe055a90836d7eefc4e34f8c17f58541d8a7bef598cd7276e653cda23d2"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def prepare(group, benchmarks, build, out):
    earlier = benchmarks / "road-crossing"
    assert digest(earlier / "prepare.py") == PREPARE
    assert digest(build) == digest(earlier / "followup/build.json") == BUILD
    assert read(build)["notebook"] == TRIAL
    runner = run_path(str(earlier / "prepare.py"))
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        folder = Path(temp) / "comparison"
        runner["prepare"](group, benchmarks, earlier / "build.json", folder)
        original = read(earlier / group / "registration.json")
        current = dict(set=group, notebook=TRIAL, build=BUILD)
        (folder / "series.json").write_text(json.dumps(current, indent=2) + "\n")
        if group == "transfer":
            for name in runner["GROUPS"][group]:
                for suffix in (".html", ".json"):
                    file = Path("games") / (name + suffix)
                    copyfile(HERE / file, folder / file)
        driver = run_path(str(folder / "circuit.py"))
        assert driver["PLAYERS"] == dict(parent=runner["RANKED"], trial=TRIAL)
        assert driver["GAMES"] == tuple(original["cases"])
        for file, expected in original["files"].items():
            if file != "series.json":
                assert digest(folder / file) == expected
        for name in driver["GAMES"]:
            case = driver["case_for"](name)
            if group == "rematch":
                assert case == original["cases"][name]
            else:
                assert case["html"] not in {item["html"] for item in original["cases"].values()}
                assert case["manifest"] not in {item["manifest"] for item in original["cases"].values()}
        folder.rename(out)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("group", choices=["rematch", "transfer"])
    for field in ("benchmarks", "build", "out"):
        cli.add_argument(field, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(**vars(args))
