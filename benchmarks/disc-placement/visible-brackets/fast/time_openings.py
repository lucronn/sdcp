"""Compare complete clipped-grid acquisition on the original three opening pictures."""

from argparse import ArgumentParser
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys
from time import thread_time_ns

import numpy as np

HERE = Path(__file__).resolve().parent


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def check(old, new, root):
    sys.path.insert(0, str(new))
    from PIL import Image
    from io import BytesIO

    def thumb(raw):
        with Image.open(BytesIO(raw)) as im:
            size = (512, round(512 * im.height / im.width))
            im.draft("RGB", size)
            return np.asarray(
                im.convert("RGB").resize(size, Image.Resampling.BILINEAR), dtype=np.int16
            )

    readers = [
        module(path / "clipped_board.py", name)
        for path, name in ((old, "previous"), (new, "revised"))
    ]
    reports = {}
    for name, folder in [
        ("narrow", root / "narrow-final"),
        ("row", root / "hosted/row/evidence/trial"),
        ("column", root / "hosted/column/evidence/trial"),
    ]:
        packets = json.loads((folder / "pictures.json").read_bytes())
        key = packets[0]["image"]
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        first = thumb(raw)
        results = [r.opening_grid(first) for r in readers]
        assert results[0] is not None and results[0] == results[1]
        grid = results[0][0]
        pictures = {k for p in packets for _, k in p["recent"]}
        for key in pictures:
            raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            rgb = thumb(raw)
            assert readers[0].read_visible(rgb, grid) == readers[1].read_visible(rgb, grid)
        costs = [[], []]
        for pair in range(12):
            for i in (0, 1) if pair % 2 == 0 else (1, 0):
                begin = thread_time_ns()
                answer = readers[i].opening_grid(first)
                elapsed = thread_time_ns() - begin
                assert answer == results[0]
                costs[i].append(elapsed / 1e6)
        reports[name] = dict(
            alternating_pairs=12,
            original_distinct_frames=len(pictures),
            previous_ms=round(median(costs[0]), 3),
            revised_ms=round(median(costs[1]), 3),
        )
    return reports


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("old", "new", "root", "output"):
        cli.add_argument(arg, type=Path)
    a = cli.parse_args()
    result = check(a.old.resolve(), a.new.resolve(), a.root.resolve())
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result)
