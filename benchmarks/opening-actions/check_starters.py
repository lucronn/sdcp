"""Translate the experiment label to the starter reader's combined module layout."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


def check(benchmarks, control, runs, build, output):
    parent = json.loads((benchmarks / "combined-briefs/build.json").read_bytes())
    receipt = json.loads((build / "build.json").read_bytes())
    notebook = build / "sdcp-contest.ipynb"
    assert receipt["mode"] == "opening-actions" and receipt["parent"] == parent["notebook"]
    assert parent["mode"] == "combined" and receipt["files"].keys() == parent["files"].keys()
    assert sha256(notebook.read_bytes()).hexdigest() == receipt["notebook"]
    for name, digest in receipt["files"].items():
        assert sha256((build / "modules" / name).read_bytes()).hexdigest() == digest
    assert {"movement.py", "targeting.py"} <= receipt["files"].keys()
    player = (build / "modules/agent.py").read_text()
    assert "from movement import table_directions" in player
    assert "return target_action(obs, COLOR_NAME, hue_mask, component_boxes)" in player

    verifier = benchmarks / "unfamiliar-game-coverage/verify_stock.py"
    with TemporaryDirectory() as scratch:
        combined = Path(scratch)
        (combined / "sdcp-contest.ipynb").write_bytes(notebook.read_bytes())
        (combined / "build.json").write_text(json.dumps(dict(receipt, mode=parent["mode"])))
        run([sys.executable, "-B", verifier, benchmarks, control, runs, combined, output], check=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "control", "runs", "build", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Enable assertions")
    check(args.benchmarks, args.control, args.runs, args.build, args.output)
