"""Reconstruct both flight steering scorecards from the published practice source and original cameras."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from analyze import audit, read

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from verify import fetch


def restore(cache):
    cache.mkdir(parents=True, exist_ok=True)
    cameras = "flight-steering-cameras.tar.zst"
    source = "practice-source.tar.gz"
    camera_digest = read(HERE / "downloads.json")[cameras]["sha256"]
    source_digest = read(HERE.parent / "downloads.json")[source]["sha256"]
    film_data = fetch(cache, "flight-visible-position-trials", cameras, camera_digest)
    package = fetch(cache, "stock-flight-balance-pictures", source, source_digest)
    with TemporaryDirectory(dir=cache) as temporary:
        root = Path(temporary)
        library = root / "source"
        with tarfile.open(package) as archive:
            archive.extractall(library, filter="data")
        subprocess.run(["tar", "-xf", film_data, "-C", root], check=True)
        assert read(root / "identity.json") == read(HERE / "identity.json")
        assert read(root / "waypoint-identity.json") == read(HERE / "waypoint-identity.json")
        for candidate in ("trial", "waypoint"):
            measured = audit(root, library, candidate)
            assert measured == read(HERE / (candidate + "-results.json"))
            print(candidate, "cash", measured["cash"], "ships", measured["ships"], "advance", measured["advance"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    args = cli.parse_args()
    restore(args.cache.resolve())
