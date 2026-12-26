"""Compare the public-game circuit with the archived Kaggle-returned notebook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
HOSTED = BENCH / "submission-output/kaggle-save/packed-native"


def read(path):
    return json.loads(path.read_bytes())


def compare(reference, candidate, *, study=HERE):
    expected = read(HOSTED / "archives.json")["files"]["mac-returned-stock.tar.gz"]
    if sha256(reference.read_bytes()).hexdigest() != expected["sha256"]:
        raise ValueError("Unexpected Kaggle reference circuit")
    checks = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/qualification.py"))
    previous = read(HOSTED / "hosted.json")["returned_sha256"]
    current = read(study / "builds.json")["trial"]
    with TemporaryDirectory() as temp:
        circuits = []
        for role, archive, notebook, agent in (
            ("reference", reference, previous, read(HOSTED / "package.json")["agent"]),
            ("candidate", candidate, current["notebook"], current["agent"]),
        ):
            folder = Path(temp) / role
            with tarfile.open(archive) as raw:
                raw.extractall(folder, filter="data")
            if read(folder / "current/practice.json")["source_sha256"] != agent:
                raise ValueError("The circuit was played by different source")
            circuits.append(checks["read_circuit"](folder / "current", notebook))
        games = checks["compare_circuits"](*circuits)
    return {"previous": previous, "candidate": current["notebook"], "games": games,
            "passed": all(r["qualifies"] and r["matching_controls"] == r["matching_pictures"] == 149
                          for r in games.values())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "reference"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument("--kit", type=Path)
    cli.add_argument("--candidate", type=Path)
    args = cli.parse_args()
    root = args.root
    archive = root / "candidate-stock.tar.gz"
    if bool(args.kit) != bool(args.candidate):
        cli.error("Supply both --candidate and --kit to play a new circuit")
    if args.kit:
        tool = BENCH / "unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py"
        subprocess.run([sys.executable, tool, root / "stock", "--kit", args.kit.resolve(),
                        "--candidate", args.candidate.resolve(), "--expected-notebook",
                        read(HERE / "builds.json")["trial"]["notebook"]], check=True)
        run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](root / "stock/records", archive)
    result = compare(args.reference, archive)
    (root / "stock.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["passed"], flush=True)
    if not result["passed"]:
        raise SystemExit("The public openings differed")
