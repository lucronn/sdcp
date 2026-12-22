"""Play the frozen second mining brief on native Linux using the public organizer."""
import json
import subprocess
import sys
import tarfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
STAGER = BENCH / "submission-output/public-roster/hosted-linux"
sys.path[:0] = [str(STAGER), str(BENCH / "animated-number-merge")]
from pack_game import pack
from prepare import stage_kit


def play(root):
    kit = root / "kit"
    root.mkdir(parents=True)
    stage_kit(kit, json.loads((STAGER / "inputs.json").read_bytes()))
    catalog = json.loads((kit / "games.json").read_bytes())
    cases = json.loads((HERE / "cases.json").read_bytes())
    catalog["games"]["cavebots"].update(cases["B"], published=False)
    (kit / "games.json").write_text(json.dumps(catalog, indent=2) + "\n")
    pins = json.loads((HERE / "identity.json").read_bytes())
    package = HERE / "practice-source.tar.gz"
    assert sha256(package.read_bytes()).hexdigest() == pins["trial_source"]
    source = root / "source"
    with tarfile.open(package) as tar:
        tar.extractall(source, filter="data")
    trial = root / "trial.ipynb"
    subprocess.run([sys.executable, "build_submission.py", trial], cwd=source, check=True)
    for role, book, identity in (
        ("trial", trial, pins["trial"]),
        ("release", BENCH / "flight-briefs/trial.ipynb", pins["prior"]),
    ):
        assert sha256(book.read_bytes()).hexdigest() == identity
        output = root / ("B-" + role)
        subprocess.run([
            sys.executable, BENCH / "unfamiliar-paddle/play.py", source, kit, book, output,
            "cavebots", "--day", "2026-07-23", "--seed-salt", "cave-second-shift", "--cave-digs",
        ], check=True)
        capture = root / "captures" / output.name
        capture.mkdir(parents=True)
        pack(output, capture, capture / "game.tar.gz", identity)
        report = json.loads((output / "practice.json").read_bytes())
        print(role, report["steps"], report["cave_builds"], report["cave_digs"], flush=True)


if __name__ == "__main__":
    play(Path(sys.argv[1]).resolve())
