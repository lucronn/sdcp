"""Independently resize every original July JPEG and verify both hosts' recorded board bytes."""
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent


def verify(path):
    capture = HERE.parent / "maze-last-flower-move"
    asset = json.loads((capture / "asset.json").read_bytes())
    assert path.stat().st_size == asset["bytes"] and sha256(path.read_bytes()).hexdigest() == asset["sha256"]
    original = json.loads(gzip.decompress((capture / "capture.json.gz").read_bytes()))["navigator"]
    boards = {}
    with tarfile.open(path, mode="r|xz") as stream:
        for member in stream:
            if member.name == "navigator.jsonl":
                rows = [json.loads(line) for line in stream.extractfile(member)]
                assert rows == original
                continue
            key = Path(member.name).stem
            data = stream.extractfile(member).read()
            assert member.name == "pictures/" + key + ".jpg" and sha256(data).hexdigest() == key and key not in boards
            with Image.open(BytesIO(data)) as image:
                width, height = image.size
                assert image.mode == "RGB" and (width, height) == (1600, 1000)
                tile = min(height / 22, width / 30)
                left, top = (width - 30*tile) / 2, (height - 20*tile) / 2
                box = (left, top, left + 30*tile, top + 20*tile)
                board = image.resize((720, 480), Image.Resampling.BILINEAR, box=box)
                boards[key] = sha256(board.tobytes()).hexdigest()
    assert len(boards) == asset["pictures"] and {r["image"] for r in original} == set(boards)
    for host in ("mac", "linux"):
        result = json.loads(gzip.decompress((HERE / (host + "-optics.json.gz")).read_bytes()))
        for observed, source in zip(result["rows"], original, strict=True):
            assert (observed["sha256"], observed["frame"]) == (source["image"], source["frame"])
            assert observed["board"] == boards[source["image"]]
    return dict(pictures=len(boards), observations=len(original), rgb_bytes_per_board=720*480*3)


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), indent=2))
