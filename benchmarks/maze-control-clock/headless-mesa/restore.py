"""Reproduce the four Linux clocks and the Mac's pictured scores from public originals."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "flight-closing"))
from verify import digest, fetch
from camera import read_camera
from live_capture import measure
from strips import RECEIPTS, read_strips


def restore(cache, strips_only=False):
    cache.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((HERE / "archives.json").read_bytes())
    for arch in ("x86_64", "aarch64"):
        for study in ("maze", "probe"):
            name = f"headless-{study}-{arch}.zip"
            if digest(HERE / name) != manifest[name]["sha256"]:
                raise ValueError(f"Changed native artifact {name}")
        original = HERE / "probe-setup"
        name = f"headless-probe-{arch}.zip"
        first = json.loads((original / "archives.json").read_bytes())
        if digest(original / name) != first[name]["sha256"]:
            raise ValueError("The first diagnostic artifact changed")
        with ZipFile(original / name) as archive:
            failed = json.loads(archive.read("probe.json"))
        if any("error" not in failed[profile] for profile in ("stock", "mesa")):
            raise ValueError("The initial diagnostic outcome differs from its report")
    subprocess.run(
        [sys.executable, HERE / "compare.py", HERE, "--check", HERE / "results.json"],
        stdout=subprocess.DEVNULL, check=True,
    )
    linux = json.loads((HERE / "results.json").read_bytes())
    endpoints = {"full": 600}
    for arch, host in linux.items():
        for profile, measured in host["runs"].items():
            endpoints[f"{arch}-{profile}"] = measured["game_s"]
    release = json.loads((BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())
    source_file = fetch(cache, release["release"], "practice-source.tar.gz", release["source"])
    name = "mac-score-strips.zip"
    strips = fetch(cache, "headless-maze-clock", name, manifest[name]["sha256"])
    name = "live-score-minute.zip"
    direct = fetch(cache, "headless-maze-clock", name, manifest[name]["sha256"])
    with TemporaryDirectory(dir=cache) as temp:
        root = Path(temp)
        source = root / "source"
        with tarfile.open(source_file) as archive:
            archive.extractall(source, filter="data")
        book = root / "rebuilt.ipynb"
        subprocess.run([sys.executable, source / "build_submission.py", book], cwd=source, check=True)
        if digest(book) != release["notebook"]:
            raise ValueError("The public source did not rebuild the tested notebook")
        expected = json.loads((HERE / "mac-scores.json").read_bytes())
        if read_strips(source, strips, endpoints) != expected:
            raise ValueError("The score strips did not reproduce the recorded readings")
        measured_minute = json.loads((HERE / "live-score-minute.json").read_bytes())["comparison"]
        if measure(source, direct, strips) != measured_minute:
            raise ValueError("The direct one-minute score recording differs from its comparison")
        if strips_only:
            print("Verified the four Linux clocks and all confirmed scores from the small score-strip archive.")
            return
        name = "mac-stock-maze-cameras.tar.zst"
        photos = fetch(cache, "headless-maze-clock", name, manifest[name]["sha256"])
        subprocess.run(["tar", "-xf", photos, "-C", root], check=True)
        folder = root / "mac-maze"
        with ZipFile(strips) as archive:
            index = json.loads(archive.read("strip-index.json"))
            if any(archive.read(name) != (folder / name).read_bytes() for name in RECEIPTS):
                raise ValueError("The cropped and complete recordings have different receipts")
        observed = read_camera(source, folder, endpoints, expected_crops=index)
        if observed != expected:
            raise ValueError("The separate camera did not reproduce its recorded scores")
        if measure(source, direct, strips, originals=folder / "decision-pictures") != measured_minute:
            raise ValueError("The one-minute strips do not reproduce the full-camera comparison")
    print("Reproduced all four full-length Linux clock tests and the separate Mac camera readings.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("--strips-only", action="store_true", help="Verify scores without downloading the full game camera")
    args = cli.parse_args()
    restore(args.cache.resolve(), args.strips_only)
