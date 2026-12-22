"""Recompute both published scorecards from the original Linux organizer outputs."""

from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from check import HERE, digest, read, verify


def verify_archives():
    manifest = read(HERE / "archives.json")
    for arch in ("x86_64", "aarch64"):
        folder = HERE / arch
        source = folder / "originals.tar.gz"
        record = manifest["archives"][arch]
        assert digest(source) == record["sha256"] and source.stat().st_size == record["bytes"]
        with TemporaryDirectory() as temp:
            proof = Path(temp)
            with tarfile.open(source) as archive:
                archive.extractall(proof, filter="data")
            assert read(proof / "machine.json")["workflow_run"] == str(manifest["workflow"])
            result = verify(proof, arch)
            assert result == read(proof / "summary.json") == read(folder / "summary.json")
            for row in result["full"]["games"]:
                print(arch, row["game"], row["game_s"], row["applied_replies"],
                      row["drawn_frames"], row["problems"])


if __name__ == "__main__":
    verify_archives()
