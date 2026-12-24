"""Replay a frozen contestant on a recorded control stream and stop at the first changed move."""

from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pack_pair import digest


def check(archive, receipt, cameras, stages):
    expected = json.loads(receipt.read_bytes())
    assert archive.name == expected["asset"] and digest(archive) == expected["sha256"]
    identity = json.loads((HERE / "builds.json").read_bytes())["trial"]
    assert digest(stages / "trial/sdcp-contest.ipynb") == identity["notebook"]
    with TemporaryDirectory(dir=stages) as directory:
        # Packed camera paths can refer to an earlier camera's identical pictures.
        subprocess.run(["tar", "--zstd", "-xf", archive, "-C", directory], check=True)
        reports = {}
        for name in cameras:
            source = Path(directory) / name
            assert source.parent == Path(directory) and source.is_dir()
            report = json.loads(subprocess.check_output([
                sys.executable, HERE.parents[1] / "replay_controls.py",
                stages / "trial/source", stages / "trial/kit", source,
            ]))
            assert report["agent"] == identity["agent"]
            reports[name] = report
    return {"archive": archive.name, "sha256": expected["sha256"], "notebook": identity["notebook"],
            "cameras": reports}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("archive", "receipt", "stages", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("cameras", nargs="+")
    a = p.parse_args()
    data = check(a.archive, a.receipt, a.cameras, a.stages.resolve())
    a.output.write_text(json.dumps(data, indent=2) + "\n")
    print([(name, value["matched_before_change"], value["recorded_decisions"])
           for name, value in data["cameras"].items()])
