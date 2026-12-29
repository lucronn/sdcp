"""Stage the registered three-notebook experiment using the published independent circuit."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from os import environ
from pathlib import Path
from runpy import run_path
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
BASE = {
    "circuit.py": "26661757cef3557b02b9ec9cde2facb69792981b342579d51db66a1243fe4fa7",
    "grade.py": "7296311486a2f03a5bea8e78299b91d68b785623fedced53902e5c9c72fa8bfa",
    "archive.py": "81c852bd4e42055f27614101bc92168674b25672828c63a3365d8b0eca9d0a78",
    "replay.py": "ebcb5693480764c4ba8c0b7b8e039c8c70f2f5ca75f81956ee5f1640a1f5bc69",
    "test_circuit.py": "a05a0fd7b8c3bdce0d58bf41cd0d4a0136d844025415220930495f21f28b72e8",
}


def runner(benchmarks, build, lab):
    lab.mkdir()
    for name, pin in BASE.items():
        data = (benchmarks / "independent-circuit" / name).read_bytes()
        if sha256(data).hexdigest() != pin:
            raise ValueError(f"Unexpected independent-circuit/{name}")
        (lab / name).write_bytes(data)
    run(["git", "apply", "--whitespace=error", HERE / "evaluation.patch"], cwd=lab,
        env=dict(environ, GIT_CEILING_DIRECTORIES=str(lab.parent)), check=True)
    copyfile(HERE / "scoring.py", lab / "scoring.py")
    data = build.read_bytes()
    candidate = json.loads(data)
    series = dict(notebook=candidate["notebook"], build=sha256(data).hexdigest())
    (lab / "series.json").write_text(json.dumps(series, indent=2) + "\n")
    driver = run_path(str(lab / "circuit.py"))
    players = driver["PLAYERS"]
    assert candidate["parent"] == players["reference"] and len(set(players.values())) == 3
    assert len(bytes.fromhex(series["notebook"])) == 32
    return driver


def prepare(benchmarks, build, output):
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        lab = Path(scratch) / "lab"
        driver = runner(benchmarks, build, lab)
        (lab / "games").mkdir()
        cases = []
        for name in driver["GAMES"]:
            for ext in (".html", ".json"):
                file = name + ext
                copyfile(HERE / "games" / file, lab / "games" / file)
            cases.append(driver["case_for"](name))
        assert len({case["html"] for case in cases}) == len(cases)
        lab.rename(output)
        print(driver["PLAYERS"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "build", "output"):
        cli.add_argument(field, type=lambda path: Path(path).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    prepare(**vars(args))
