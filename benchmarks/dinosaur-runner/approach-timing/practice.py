"""Run a paired Dinosaur course through the public organizer and retain the cameras."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from score import HERE, SALTS, duration, recount

BENCH = HERE.parents[1]


def play(root, course, sdk, harness, selected, candidate):
    evidence = root / "evidence"
    evidence.mkdir(exist_ok=True)
    builds = json.loads((HERE / "builds.json").read_bytes())
    pack = run_path(str(BENCH / "unfamiliar-paddle/pack.py"))["pack"]
    books = {"release": selected, "trial": candidate}
    order = ("trial", "release") if course in ("b", "a-long", "c-long") else ("release", "trial")
    for role in order:
        book = books[role]
        assert sha256(book.read_bytes()).hexdigest() == builds[role]["notebook"]
        name = f"{course}-{role}"
        run = root / name
        command = [sys.executable, BENCH / "unfamiliar-paddle/play.py", harness, sdk, book, run,
                   "field-a", "--day", "2026-12-26", "--minutes", str(duration(course) / 60)]
        if SALTS[course]:
            command += ["--seed-salt", SALTS[course]]
        if role == order[1]:
            command += ["--reuse-camera", root / f"{course}-{order[0]}" / "pictures"]
        if not (run / "practice.json").is_file():
            with (root / (name + ".log")).open("x") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        archive = evidence / (name + ".tar.xz")
        if not archive.exists():
            pack(run, archive, extra_files=["notebook/listening.json"])
    result = recount(evidence, course)
    (evidence / (course + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    print(result, flush=True)


def stage(root):
    host = BENCH / "submission-output/public-roster/hosted-linux/prepare.py"
    stages = run_path(str(host))
    previous = root / "selected"
    stages["stage"](previous, notebook_release=json.loads((HERE / "release.json").read_bytes()),
                    keep_source_archive=True)
    source = json.loads((HERE.parent / "protocol.json").read_bytes())
    upstream = root / "upstream"
    for name, expected in source["files"].items():
        p = upstream / name
        p.parent.mkdir(parents=True, exist_ok=True)
        url = "https://raw.githubusercontent.com/wayou/t-rex-runner/" + source["revision"] + "/" + name
        p.write_bytes(stages["verified"](stages["fetch"](url), expected, name))
    kit = root / "runner-kit"
    run_path(str(HERE.parent / "prepare.py"))["prepare"](upstream, previous / "kit", kit)
    builder = BENCH / "racing-health/racing-side-clearance"
    sys.path.insert(0, str(builder))
    candidate = root / "candidate"
    built = run_path(str(builder / "release_package.py"))["package"](
        previous / "practice-source.tar.gz", kit, candidate, study=HERE, test_pattern="test_runner_full_landing.py")
    assert built == json.loads((HERE / "package.json").read_bytes())
    return kit, previous / "source", previous / "sdcp-contest.ipynb", candidate / "sdcp-contest.ipynb"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda s: Path(s).resolve())
    cli.add_argument("course", choices=SALTS)
    args = cli.parse_args()
    args.root.mkdir()
    play(args.root, args.course, *stage(args.root))
