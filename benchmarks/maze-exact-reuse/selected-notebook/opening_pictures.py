"""Select the source JPEGs from the separate installed game for the optical comparison."""

import json
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory


def extract(evidence, destination):
    recorded = json.loads((evidence / "linux-installation.json").read_bytes())["turns"]
    destination.mkdir()
    rows = []
    with tarfile.open(evidence / "linux-maze-opening.tar.gz") as tape:
        for source, member in zip(recorded[:16], tape.getmembers(), strict=True):
            frame = int(Path(member.name).stem)
            picture = tape.extractfile(member).read()
            expected = source["image_sha256"]
            assert source["frame"] == frame and sha256(picture).hexdigest() == expected
            (destination / (expected + ".jpg")).write_bytes(picture)
            rows.append(dict(group="installed-opening", frame=frame, sha256=expected))
    assert [r["frame"] for r in rows] == list(range(4, 65, 4))
    (destination / "manifest.json").write_text(json.dumps(rows) + "\n")


def verify_boards():
    from check import HERE, PREVIOUS, read
    from PIL import Image

    tile = 1000 / 22
    left, top = (1600 - 30 * tile) / 2, (1000 - 20 * tile) / 2
    box = (left, top, left + 30 * tile, top + 20 * tile)
    hosts = [
        read(HERE / f"{host}-opening-optics.json.gz")["rows"]
        for host in ("mac", "linux")
    ]
    with TemporaryDirectory() as scratch:
        folder = Path(scratch) / "pictures"
        extract(PREVIOUS, folder)
        manifest = read(folder / "manifest.json")
        for entry, mac, linux in zip(manifest, *hosts, strict=True):
            assert all(entry[key] == mac[key] == linux[key] for key in entry)
            with Image.open(folder / (entry["sha256"] + ".jpg")) as image:
                assert (
                    image.format == "JPEG"
                    and image.mode == "RGB"
                    and image.size == (1600, 1000)
                )
                board = image.resize((720, 480), Image.Resampling.BILINEAR, box=box)
            assert sha256(board.tobytes()).hexdigest() == mac["board"] == linux["board"]
    print(
        f"{len(manifest)} full RGB boards matched both executed notebooks' optical reports."
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        verify_boards()
    else:
        extract(*map(Path, sys.argv[1:]))
