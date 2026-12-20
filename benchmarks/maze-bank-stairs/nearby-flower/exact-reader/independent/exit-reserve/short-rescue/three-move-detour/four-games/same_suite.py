"""Freeze one source suite and run it against the native notebook on either host."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import unittest

HERE = Path(__file__).resolve().parent
SOURCE_DIRS = ("tests", "practice_assets")


def digest(data):
    return sha256(data).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def sources(project):
    files = [p for p in project.iterdir() if p.is_file() and p.suffix in {".py", ".c", ".html", ".png", ".json"}]
    for name in SOURCE_DIRS:
        files.extend(p for p in (project / name).rglob("*") if p.is_file()
                     and "__pycache__" not in p.parts and p.name != ".DS_Store")
    return sorted(files)


def freeze(project, archive, manifest):
    hashes = {}
    with tarfile.open(archive, "x:gz") as target:
        for path in sources(project):
            name = path.relative_to(project).as_posix()
            data = path.read_bytes()
            member = tarfile.TarInfo(name)
            member.size = len(data)
            target.addfile(member, BytesIO(data))
            hashes[name] = digest(data)
    write(manifest, hashes)


class PassedTests(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.successes = []

    def addSuccess(self, test):
        self.successes.append(test.id())
        super().addSuccess(test)


def test_ids(out):
    suite = unittest.defaultTestLoader.discover("tests")
    result = unittest.TextTestRunner(resultclass=PassedTests).run(suite)
    assert result.wasSuccessful() and len(set(result.successes)) == len(result.successes) == result.testsRun
    write(out, sorted(result.successes))


def run(project, kit, book, archive, manifest, output, identity=None):
    ids = json.loads((identity or HERE.parent / "identity.json").read_bytes())
    assert digest(book.read_bytes()) == ids["candidate"]
    hashes = json.loads(manifest.read_bytes())
    output.mkdir(exist_ok=False)
    source = output / "source"
    with tarfile.open(archive, "r|gz") as tar:
        seen = set()
        for member in tar:
            name = member.name
            assert member.isfile() and name in hashes and name not in seen
            assert not Path(name).is_absolute() and ".." not in Path(name).parts
            data = tar.extractfile(member).read()
            assert digest(data) == hashes[name]
            dest = source / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(data)
            seen.add(name)
        assert seen == hashes.keys()
    base = project / "runs/maze-bank-stairs-20261220/nearby-flower/exact-reader"
    candidate = output / "candidate.ipynb"
    shutil.copyfile(book, candidate)
    frozen = json.loads((base / "built/identity.json").read_bytes())["candidate_sources"]
    frozen["agent.py"] = ids["agent_sha256"]
    write(output / "identity.json", dict(candidate_sources=frozen))
    target = output / "candidate-project"
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (target, kit))), GGA_ROOT=str(kit),
               PYTHONDONTWRITEBYTECODE="1")
    with (output / "suite.log").open("x") as log:
        def command(*args, cwd=None):
            subprocess.run([sys.executable, *args], env=env, cwd=cwd, check=True, stdout=log, stderr=subprocess.STDOUT)
        command(base / "tools/extract_runtime.py", candidate, output / "trial", ids["candidate"])
        command(base / "tools/suite.py", source, kit, output)
        command(target / "build_submission.py", output / "ordinary.ipynb")
        assert (output / "ordinary.ipynb").read_bytes() == candidate.read_bytes()
        command(Path(__file__).resolve(), "ids", output / "passed-tests.json", cwd=target)
    passed = (output / "passed-tests.json").read_bytes()
    native = sorted(p.name for p in (output / "trial").glob("*.so"))
    assert len(native) == 6
    kit_files = [p for name in ("gga", "kaggle_evaluation") for p in (kit / name).rglob("*.py")]
    kit_files += [kit / name for name in ("games.json", "assets.sha256", "dataset_provenance.json")]
    kit_hashes = {p.relative_to(kit).as_posix(): digest(p.read_bytes()) for p in sorted(kit_files)}
    report = dict(system=platform.system(), arch=platform.machine(), python=platform.python_version(),
                  notebook=ids["candidate"], agent=ids["agent_sha256"], builder_matches=True, native=native,
                  source_files=len(hashes), source_manifest_sha256=digest(manifest.read_bytes()),
                  organizer_files=len(kit_hashes), organizer_sha256=digest(json.dumps(kit_hashes, sort_keys=True).encode()),
                  suite_tools={f: digest((base / "tools" / f).read_bytes()) for f in ("suite.py", "extract_runtime.py")},
                  passed_tests=len(json.loads(passed)), passed_ids_sha256=digest(passed))
    write(output / "result.json", report)
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command, fields in (("freeze", ("project", "archive", "manifest")), ("ids", ("out",)),
                            ("run", ("project", "kit", "book", "archive", "manifest", "output"))):
        subparser = sub.add_parser(command)
        for field in fields:
            subparser.add_argument(field, type=lambda p: Path(p).resolve())
        if command == "run":
            subparser.add_argument("--identity", type=Path)
    options = vars(parser.parse_args())
    command = options.pop("command")
    {"freeze": freeze, "ids": test_ids, "run": run}[command](**options)
