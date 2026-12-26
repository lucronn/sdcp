"""Compare the actual Mac fixtures with new installations from the verified full SDK."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
from tempfile import TemporaryDirectory

from run import BENCH, CRATES, read_json, write


def runtime_files(root):
    files = []
    for name in ("gga", "kaggle_evaluation", "assets"):
        files.extend(f for f in (root / name).rglob("*") if f.is_file() and "__pycache__" not in f.parts)
    return {f.relative_to(root).as_posix(): sha256(f.read_bytes()).hexdigest() for f in sorted(files)}


def verify(root, kit):
    pins = read_json(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")
    assert all(sha256((kit/n).read_bytes()).hexdigest() == v for n,v in pins["files"].items())
    fixtures = {}
    for case in ("79", "100", "153", "mirrored"):
        with TemporaryDirectory() as scratch:
            dest = Path(scratch) / "kit"
            if case == "mirrored":
                shutil.copytree(kit, dest, ignore=shutil.ignore_patterns("assets", ".git", "__pycache__"))
                run_path(str(CRATES / "pictured-movement/play.py"))["install"](dest, "both")
            else:
                run_path(str(CRATES / "wall-scanlines/games.py"))["stage"](kit, dest, int(case), [1050, 880])
            folder = root / (case+"-1") / ("kit-"+case)
            actual = runtime_files(folder)
            expected = runtime_files(dest)
            assert actual == expected, (case, actual.keys() ^ expected.keys(),
                                        [n for n in actual.keys() & expected.keys() if actual[n] != expected[n]])
            used, rebuilt = (read_json(f / "games.json") for f in (folder, dest))
            differences = {k:{"used": used.get(k), "rebuilt": rebuilt.get(k)}
                           for k in used.keys() | rebuilt.keys() if used.get(k) != rebuilt.get(k)}
            assert differences.keys() <= {"comment", "default_minutes"}
            times = [read_json(root / (case+"-1") / (case+"-"+role) / "practice.json")["game_s"]
                     for role in ("previous", "candidate")]
            assert times == [30, 30]
            fixtures[case] = dict(files=actual, registry_differences=differences, actual_clock_seconds=times)
    return {"full_sdk_files": len(pins["files"]), "commit": pins["commit"], "fixtures": fixtures}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "kit", "output"):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    write(a.output,verify(a.root,a.kit))
