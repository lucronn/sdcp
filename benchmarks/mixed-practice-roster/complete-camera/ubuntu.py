"""Record and replay a fresh public race on native Ubuntu from the frozen practice release."""

from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
MIXED = HERE.parent
BENCH = MIXED.parent


def measure(root):
    root.mkdir()
    out = root / "results"
    out.mkdir()
    pins = json.loads((MIXED / "releases.json").read_bytes())["trial"]
    package = root / "package"
    run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))[
        "stage"
    ](package, notebook_release=pins)
    source, kit, book = (package / s for s in ("source", "kit", "sdcp-contest.ipynb"))
    assert sha256(book.read_bytes()).hexdigest() == pins["notebook"]
    subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", HERE, "-p", "test_*.py"],
        env={**os.environ, "PYTHONPATH": str(kit)},
        check=True,
    )
    live = root / "camera"
    scripts = BENCH / "unfamiliar-paddle"
    start = monotonic()
    subprocess.run(
        [
            sys.executable,
            scripts / "play.py",
            source,
            kit,
            book,
            live,
            "off_line",
            "--day",
            "2028-06-18",
            "--seed-salt",
            "eight-game-handoff",
            "--minutes",
            ".5",
            "--published",
        ],
        check=True,
    )
    (out / "linux-live-time.json").write_text(
        json.dumps({"wall_s": monotonic() - start}, indent=2) + "\n"
    )
    pack = run_path(str(MIXED / "evidence.py"))["archive"]
    receipt = pack(live, out / "ubuntu-race.tar.gz")
    (out / "linux-archive.json").write_text(json.dumps(receipt, indent=2) + "\n")
    for mode, extra in (("original", []), ("empty", ["--diagnose-empty-program"])):
        folder = root / mode
        subprocess.run(
            [
                sys.executable,
                scripts / "camera_replay.py",
                live,
                book,
                folder,
                "--official",
                kit,
                "--practice-source",
                source,
                *extra,
            ],
            check=True,
        )
        for name in ("comparison.json", "comparisons.jsonl"):
            (out / f"linux-{mode}-{name}").write_bytes((folder / name).read_bytes())


if __name__ == "__main__":
    measure(Path(sys.argv[1]).resolve())
