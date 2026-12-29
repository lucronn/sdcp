"""Stage the original six games with revision 19 in the comparison slot."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree
import sys
from tempfile import TemporaryDirectory


BASE = "fd6401005c4c20e99d58073f81b34865a7c34c5f39a228a745c7223a9cbbcf86"


def prepare(benchmarks, build, output):
    if output.exists():
        raise FileExistsError(output)
    first = benchmarks / "round-entry"
    runner = run_path(str(first / "independent/prepare.py"))["runner"]
    prior = first / "caption"
    previous = json.loads((prior / "build.json").read_bytes())
    candidate = json.loads(build.read_bytes())
    assert candidate["previous"] == previous["notebook"] == BASE
    record = (prior / "fresh/registration.json").read_bytes()
    assert sha256(record).hexdigest() == "746a0c385d8c62117372b10501fb67c4e5ced72c3e7a0c1d2183b138f4e87736"
    cases = json.loads(record)["cases"]
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "lab"
        runner(benchmarks, build, stage)
        copytree(prior / "independent/games", stage / "games")
        path = stage / "circuit.py"
        original = path.read_text()
        old = '"reference": "' + candidate["parent"] + '"'
        assert original.count(old) == 1
        path.write_text(original.replace(old, '"reference": "' + BASE + '"'))
        driver = run_path(str(path))
        assert driver["PLAYERS"]["reference"] == BASE and len(set(driver["PLAYERS"].values())) == 3
        assert cases == {name: driver["case_for"](name) for name in driver["GAMES"]}
        stage.rename(output)
        print(driver["PLAYERS"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "build", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    prepare(**vars(args))
