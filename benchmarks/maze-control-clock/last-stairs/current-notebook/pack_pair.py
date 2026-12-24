"""Archive the two original cameras and verify the compressed bytes against the source files."""

from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import file_digest
from pathlib import Path
import json
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "flight-closing/stock-clock/steering/held-clearance"))
from pack import RECEIPTS, recording_receipts, write_archive


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


@contextmanager
def zstd_members(archive):
    """Read each member in order, including archives too large to expand beside the download."""
    with subprocess.Popen(["zstd", "-dc", archive], stdout=subprocess.PIPE) as decoder:
        try:
            with tarfile.open(fileobj=decoder.stdout, mode="r|") as stream:
                yield stream
            decoder.stdout.read()
        finally:
            decoder.stdout.close()
        if decoder.wait():
            raise ValueError(f"Could not decompress {archive}")


def pack_pair(folder, board, output):
    games = [board + "-" + role for role in ("released", "trial")]
    temp = output.with_suffix(".part")
    temp.unlink(missing_ok=True)
    summary = write_archive(folder, temp, True, games, picture_order="time")
    expected = {}
    for name in games:
        path = folder / name
        for photo in (path / "decision-pictures").iterdir():
            expected[photo.relative_to(folder).as_posix()] = photo.stem
        for receipt in recording_receipts(path):
            expected[name + "/" + receipt] = digest(path / receipt)
    verified = {}
    with zstd_members(temp) as archive:
        for member in archive:
            if member.islnk():
                actual = verified[member.linkname]
            else:
                assert member.isfile()
                actual = file_digest(archive.extractfile(member), "sha256").hexdigest()
            assert member.name not in verified and actual == expected[member.name]
            verified[member.name] = actual
    assert verified == expected
    if output.exists():
        assert digest(output) == digest(temp)
        temp.unlink()
    else:
        temp.replace(output)
    return {
        "asset": output.name,
        "bytes": output.stat().st_size,
        "sha256": digest(output),
        **summary,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("board")
    p.add_argument("output", type=Path)
    a = p.parse_args()
    print(
        json.dumps(pack_pair(a.folder.resolve(), a.board, a.output.resolve()), indent=2)
    )
