"""Verify the timing result and eligibility counts using the public original cameras."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from verify import fetch


def restore(cache):
    cache.mkdir(parents=True, exist_ok=True)
    stock = "stock-flight-balance-pictures"
    steering = "flight-visible-position-trials"
    archives = [
        (stock, "practice-source.tar.gz", HERE.parents[1] / "downloads.json", None),
        (stock, "full-stock-flight.tar.zst", HERE.parents[1] / "downloads.json", "first-stock-flight"),
        (steering, "flight-steering-cameras.tar.zst", HERE.parent / "downloads.json", "stock-released"),
        (steering, "reserve-loss-cameras.tar.zst", HERE.parent / "reserves/loss-downloads.json", "fresh-released"),
        (steering, "before-loss-cameras.tar.zst", HERE / "downloads.json", None),
    ]
    with TemporaryDirectory(dir=cache) as directory:
        root = Path(directory)
        source = root / "source"
        for tag, name, manifest, member in archives:
            expected = json.loads(manifest.read_bytes())[name]["sha256"]
            asset = fetch(cache, tag, name, expected)
            if name == "practice-source.tar.gz":
                with tarfile.open(asset) as archive:
                    archive.extractall(source, filter="data")
            else:
                cmd = ["tar", "-xf", asset, "-C", root]
                if member:
                    cmd.append(member)
                subprocess.run(cmd, check=True)
        for script, args, expected in [
            ("audit.py", [source, root], "results.json"),
            ("windows.py", [source, root / "first-stock-flight", root / "fresh-released"], "windows.json"),
        ]:
            observed = subprocess.check_output([sys.executable, HERE / script, *args])
            if json.loads(observed) != json.loads((HERE / expected).read_bytes()):
                raise ValueError(f"The original cameras did not reproduce {expected}")
            print("Reproduced", expected, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    restore(parser.parse_args().cache.resolve())
