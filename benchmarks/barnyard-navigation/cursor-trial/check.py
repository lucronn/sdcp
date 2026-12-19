"""Recalculate scene movement from the original Barnyard Brimstone VM crops."""

from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import clear_of_cursor, position, reference

ROWS = (16, 30, 46, 68, 92)


def read(archive, name):
    return archive.extractfile("./" + name).read()


def frame(archive, row):
    with Image.open(BytesIO(read(archive, row["file"]))) as picture:
        assert picture.size == (250, 170)
        return picture.convert("RGB")


def crate_edge(im):
    # Independent check on the brown vertical board at the left edge of this crate.
    # A majority of the scanlines must have the same first matching run of five pixels.
    def wood(x, y):
        r, g, b = im.getpixel((x, y))
        return 168 <= r <= 173 and 114 <= g <= 120 and 91 <= b <= 97

    edges = []
    for y in range(57, 74):
        edge = next(
            (x for x in range(55, 211) if all(wood(x + j, y) for j in range(5))), None
        )
        if edge is not None:
            edges.append(edge)
    assert len(edges) >= 12
    center = int(median(edges))
    assert sum(abs(x - center) <= 1 for x in edges) >= 12
    return center


def timing(rows):
    for a, b in zip(rows, rows[1:]):
        assert a["frame"] < b["frame"] and a["observed_ns"] < b["observed_ns"]
        if "key" in b:
            assert b["down"] < b["up"] and b["key"] in ("KeyA", "KeyD")
            assert (
                a["observed_ns"]
                < b["input_start_ns"]
                < b["input_end_ns"]
                <= b["observed_ns"]
            )


def check():
    with tarfile.open(HERE / "originals.tar.gz") as archive:

        def trial(name):
            return json.loads(read(archive, name + ".json"))

        original = trial("left")
        rows = original["rows"]
        timing(rows)
        assert rows[-1]["key"] == "KeyA"
        images = [frame(archive, row) for row in rows]
        # The pointer stayed at the respawn click. Coordinates are relative to the crop.
        screen_cursor = json.loads(
            (HERE / "cursor-after-first-trial.json").read_bytes()
        )
        cx, cy = screen_cursor["x"], screen_cursor["y"]
        box = original["bounds"]
        cursor = (cx - box[0], cy - box[1])
        unmasked = reference(images[0], rows=ROWS)
        masked = reference(images[0], cursor=cursor, rows=ROWS)
        assert not clear_of_cursor(*unmasked[:2], cursor)
        assert clear_of_cursor(*masked[:2], cursor)
        assert unmasked[:2] == reference(images[0])[:2]
        ordinary = [position(im, unmasked) for im in images]
        corrected = [position(im, masked, cursor=cursor) for im in images]
        edges = [crate_edge(im) for im in images]
        assert ordinary == [r["x"] for r in rows] and len(set(ordinary)) == 1
        assert corrected[0] == corrected[1] and edges[0] == edges[1]
        assert corrected[-1] - corrected[1] >= 8
        assert abs((edges[-1] - edges[1]) - (corrected[-1] - corrected[1])) <= 1

        live = {}
        for name in ("second-right", "second-left"):
            run = trial(name)
            rows = run["rows"]
            timing(rows)
            positions, edges_live = [], []
            for i, row in enumerate(rows):
                cursor = tuple(
                    c - origin for c, origin in zip(row["cursor"], run["bounds"])
                )
                im = frame(archive, row)
                if i == 0:
                    landmark = reference(im, cursor=cursor, rows=ROWS)
                    assert list(landmark[:2]) == run["reference_top_left"]
                positions.append(position(im, landmark, cursor=cursor))
                edges_live.append(crate_edge(im))
            assert positions == [r["x"] for r in rows]
            keys = [r["key"] for r in rows if "key" in r]
            if name == "second-right":
                assert keys == ["KeyD", "KeyA"] and run["result"] == "returned"
                assert (
                    abs(positions[2] - positions[1]) >= 8
                    and abs(edges_live[2] - edges_live[1]) >= 8
                )
                assert (
                    abs(positions[-1] - positions[1]) <= 4
                    and abs(edges_live[-1] - edges_live[1]) <= 4
                )
            else:
                assert keys == ["KeyA"] and positions[-1] is None
                assert run["result"] == "outbound displacement unverified"
            live[name] = dict(
                outcome=run["result"],
                landmark=positions,
                crate_edge=edges_live,
                keys=keys,
            )
    return dict(
        same_strafe=dict(
            original=ordinary, excluding_cursor=corrected, crate_edge=edges
        ),
        live=live,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
