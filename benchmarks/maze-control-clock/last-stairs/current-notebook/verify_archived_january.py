"""Download the January originals and compare the streamed audit with the published full reconstruction."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from audit_archive import HERE, audit_archive
from measure import read
from trial import build

BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import stage
sys.path.insert(0, str(BENCH / "flight-closing"))
from verify import fetch


def verify(cache):
    cache.mkdir(parents=True, exist_ok=True)
    original_name = "january-cameras.tar.zst"
    expected = read(HERE.parent / "archives.json")[original_name]["sha256"]
    archive = fetch(cache, "maze-finish-clock", original_name, expected)
    with TemporaryDirectory(dir=cache) as tmp:
        stages = Path(tmp)
        stock = stages / "released"
        trial = stages / "trial"
        stage(stock, notebook_release=read(BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json"))
        build(stock, trial)
        for player in (stock, trial):
            cells = read(player / "sdcp-contest.ipynb")["cells"]
            helpers, = (cell for cell in cells if cell["id"] == "native-helpers")
            subprocess.run([sys.executable, "-c", "".join(helpers["source"]) + "\nassert all(results.values())"],
                           cwd=player / "source", check=True)
        result, usage = audit_archive(stages, archive, expected, "january", HERE.parent / "identity.json",
                                      HERE / "flower-then-stairs/january-schedule.json")
    comparison = dict(result["comparison"])
    comparison["valid_comparison"] = comparison.pop("pre_move_opening_receipt_valid")
    if comparison != read(HERE.parent / "results.json")["pairs"]["paired_january"] or not result["valid_comparison"]:
        raise ValueError("Original January scorecard differs from its published reconstruction")
    return {"archive": original_name, "sha256": expected, "original_comparison_reproduced": True,
            "release_confirmed": comparison["release"]["best"]["score"],
            "stair_first_confirmed": comparison["trial"]["best"]["score"], **usage}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = verify(args.cache.resolve())
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
