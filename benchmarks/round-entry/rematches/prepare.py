"""Stage the original six games with revision 20 in the comparison slot."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree
import sys
from tempfile import TemporaryDirectory


BASE = "5793a639c462a7fdcb984386a6de2b6b62f41b4d97cafffcd49b693848e82d78"


def prepare(benchmarks, build, output):
    if output.exists():
        raise FileExistsError(output)
    first = benchmarks / "round-entry"
    runner = run_path(str(first / "independent/prepare.py"))["runner"]
    prior = first / "pairing"
    previous = json.loads((prior / "build.json").read_bytes())
    candidate = json.loads(build.read_bytes())
    assert candidate["previous"] == previous["notebook"] == BASE
    record = (prior / "rematch/registration.json").read_bytes()
    assert sha256(record).hexdigest() == "93d4cdf2b4c91b8c0764c3e2190df45d118af3535ac399b80f59ac073a6190fd"
    cases = json.loads(record)["cases"]
    output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "lab"
        runner(benchmarks, build, stage)
        copytree(first / "caption/independent/games", stage / "games")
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
