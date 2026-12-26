"""Reproduce the frozen contestants and play a paired upstream game on native Linux."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from archive import export
from audit import measure
from play import HERE
from rounds import play_pair

BENCH = HERE.parents[1]


def run(root, case):
    root.mkdir(parents=True)
    proof = root / "evidence"
    proof.mkdir()
    prep = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    parent, trial = root / "selected", root / "trial"
    pin = json.loads((HERE / "release.json").read_bytes())
    prep["stage"](parent, notebook_release=pin, keep_source_archive=True)
    sdk = parent / "kit"
    run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](parent)
    (parent / "installed").symlink_to(parent / "source", target_is_directory=True)
    sys.path.insert(0, str(BENCH / "racing-health/racing-side-clearance"))
    builder = run_path(str(BENCH / "racing-health/racing-side-clearance/release_package.py"))
    record = builder["package"](parent / "practice-source.tar.gz", sdk, trial, study=HERE,
                                test_pattern="test_rectangular_tiles.py")
    expected = json.loads((HERE / "package.json").read_bytes())
    if record != expected:
        raise ValueError("Frozen source, notebook or complete installed suite did not reproduce")
    (proof / "package.json").write_text(json.dumps(record, indent=2) + "\n")
    upstream = root / "upstream"
    name = "fifteen-upstream.tar.gz"
    pins = json.loads((HERE.parent / "arrow-direction/archives.json").read_bytes())
    raw = prep["fetch"]("https://github.com/lucronn/sdcp/releases/download/numbered-tile-arrow-direction/" + name)
    prep["verified"](raw, pins[name]["sha256"], name)
    with tarfile.open(fileobj=BytesIO(raw)) as tar:
        tar.extractall(upstream, filter="data")
    live = root / "games"
    play_pair(live, upstream, sdk, parent, trial, case)
    export(live, case, proof / ("ubuntu-" + case + ".tar.gz"))
    result = measure(live, case, sdk, parent / "source", proof)
    if not result["passed"]:
        raise SystemExit("The original games missed a registered requirement. See result.json.")


def score_retained(root, case, proof):
    if json.loads((proof / "package.json").read_bytes()) != json.loads((HERE / "package.json").read_bytes()):
        raise ValueError("The measured run used a different trial")
    root.mkdir(parents=True)
    parent = root / "selected"
    prep = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
    prep["stage"](parent, notebook_release=json.loads((HERE / "release.json").read_bytes()))
    with tarfile.open(proof / ("ubuntu-" + case + ".tar.gz")) as tar:
        tar.extractall(root / "games", filter="data")
    if not measure(root / "games", case, parent / "kit", parent / "source", proof)["passed"]:
        raise SystemExit("See the preserved result.json for the missed requirement.")

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("case", choices=("portrait", "landscape", "square"))
    cli.add_argument("--evidence", type=Path, help="Score a completed native run using its original evidence.")
    args = cli.parse_args()
    if args.evidence:
        score_retained(args.root.resolve(), args.case, args.evidence.resolve())
    else:
        run(args.root.resolve(), args.case)
