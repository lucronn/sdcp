"""Download both public score recordings and repeat their timing on one native host."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from time_scores import timed

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "flight-closing"))
from verify import fetch


def run(cache):
    cache.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((HERE / "archives.json").read_bytes())
    player = json.loads((BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())
    source = fetch(cache, player["release"], "practice-source.tar.gz", player["source"])
    photos = "mac-stock-maze-cameras.tar.zst"
    strips = "mac-score-strips.zip"
    full = fetch(cache, "headless-maze-clock", photos, manifest[photos]["sha256"])
    small = fetch(cache, "headless-maze-clock", strips, manifest[strips]["sha256"])
    with TemporaryDirectory(dir=cache) as tmp:
        root = Path(tmp)
        with tarfile.open(source) as archive:
            archive.extractall(root / "source", filter="data")
        subprocess.run(["tar", "-xf", full, "-C", root], check=True)
        report = timed(root / "source", root / "mac-maze", small)
    expected = json.loads((HERE / "mac-scores.json").read_bytes())
    expected["best_at"] = {"full": expected["best_at"]["full"]}
    checksum = sha256(json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if report["warmup"]["full"]["result_sha256"] != checksum:
        raise ValueError("The original pictures did not reproduce the Mac score timeline")
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("result", type=Path)
    args = cli.parse_args()
    result = run(args.cache.resolve())
    args.result.write_text(json.dumps(result, indent=2) + "\n")
    print(result["machine"], result["median_wall_s"], result["ratio"], result["passed_twofold"])
