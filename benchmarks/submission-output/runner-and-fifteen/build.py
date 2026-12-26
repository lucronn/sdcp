"""Combine the two published sources in both orders and build the measured notebook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
RUNNER = BENCH / "dinosaur-runner/approach-timing"
PUZZLE = BENCH / "numbered-tiles/keyboard-shortcuts/confirmed-route"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def variant(archive, published, addition, test_name, destination):
    identity = json.loads((published / "package.json").read_bytes())
    if digest(archive) != identity["source"]:
        raise ValueError("The input source differs from its published release")
    with tarfile.open(archive) as source:
        source.extractall(destination, filter="data")
    if digest(destination / "agent.py") != identity["agent"]:
        raise ValueError("The participant differs from its release")
    subprocess.run(["patch","-p1","-i",addition/"planner.patch"], cwd=destination,check=True)
    test = destination/"tests"/test_name
    if test.exists():
        raise FileExistsError(test)
    shutil.copyfile(addition/test_name, test)


def build(root, runner, puzzle, kit):
    root.mkdir()
    staged = root/"staged"
    variant(puzzle, PUZZLE, RUNNER, "test_runner_full_landing.py", staged)
    mirror = root/"reverse-order"
    variant(runner, RUNNER, PUZZLE, "test_confirmed_route.py", mirror)
    def manifest(folder):
        return {p.relative_to(folder).as_posix(): digest(p) for p in folder.rglob("*") if p.is_file()}
    files = manifest(staged)
    if files != manifest(mirror):
        raise ValueError("The two patch orders produce different source")
    books = []
    for n,folder in enumerate((staged,mirror)):
        book = root/f"check-{n}.ipynb"
        subprocess.run([sys.executable,"build_submission.py",book],cwd=folder,check=True)
        books.append(digest(book))
    if books[0] != books[1]:
        raise ValueError("The two patch orders produce different notebooks")
    sys.path.insert(0,str(BENCH/"racing-health/racing-side-clearance"))
    from release_package import pack_staged
    previous = json.loads((PUZZLE/"package.json").read_bytes())
    metadata = pack_staged(staged,kit,root,previous,{"agent":files["agent.py"],"notebook":books[0],
                          "additional_native_helpers":["fifteen_walk_v1.so"]})
    if metadata["installed_tests"] != previous["installed_tests"] + 2:
        raise ValueError("The two runner tests were not added to the complete suite")
    return {"runner_source":digest(runner), "puzzle_source":digest(puzzle), "identical_files":len(files),
            "identical_manifest_sha256":sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),
            "both_notebooks":books,"package":metadata}


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("root","runner","puzzle","kit"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    print(json.dumps(build(**vars(p.parse_args())), indent=2))
