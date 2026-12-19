"""Remeasure the crate's outside edge on scanlines omitted by the live edge reader."""

import io
import json
from pathlib import Path
from statistics import median
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
ROUTES = (
    "route-revisit",
    "edge-route",
    "settle-route",
    "clear-right",
    "pulse-right",
    "marked-return",
)


def edge(image):
    pixels = image.convert("RGB").load()
    xs = []
    for y in (145, 147, 149, 151, 153, 155):

        def face(x):
            r, g, b = pixels[x, y]
            return (
                190 <= r <= 205
                and 174 <= g <= 189
                and 160 <= b <= 179
                and 12 <= r - g <= 22
            )

        x = next(
            x
            for x in range(2, image.width - 6)
            if not face(x - 1) and all(face(i) for i in range(x, x + 5))
        )
        xs.append(x)
    assert max(xs) - min(xs) <= 2
    return round(median(xs))


def check(archive):
    results = {}
    prior_end = 0
    for name in ROUTES:
        rec = json.load(archive.extractfile("evidence/" + name + ".json"))
        rows = rec["rows"]
        assert rec["bounds"] == [430, 345, 250, 160] and rec["tolerance"] == 3
        assert rows[0]["observed_ns"] > prior_end and rows[0].get("key") is None
        assert rows[1].get("key") is None and len(rows) >= 3
        start = rows[1]["observed_ns"]
        samples = []
        last_up = 0
        for i, row in enumerate(rows):
            if i:
                assert (
                    row["observed_ns"] > rows[i - 1]["observed_ns"]
                    and row["frame"] > rows[i - 1]["frame"]
                )
            assert row["cursor"][1] > 505
            if row.get("key"):
                assert (
                    row["key"] in ("KeyA", "KeyD") and last_up < row["down"] < row["up"]
                )
                assert (
                    rows[i - 1]["observed_ns"]
                    < row["input_start_ns"]
                    < row["input_end_ns"]
                    < row["observed_ns"]
                )
                last_up = row["up"]
            with Image.open(
                io.BytesIO(archive.extractfile("evidence/" + row["file"]).read())
            ) as im:
                assert im.size == (250, 160)
                x = edge(im)
            samples.append(
                dict(
                    frame=row["frame"],
                    seconds=round((row["observed_ns"] - start) / 1e9, 3),
                    x=x,
                    reported_x=row["x"],
                    key=row.get("key"),
                    file=row["file"],
                )
            )
        for sample in samples:
            sample["offset"] = sample["x"] - samples[1]["x"]
            sample["reported_offset"] = sample["reported_x"] - samples[1]["reported_x"]
        stops = []
        for leg, goal in zip(rec["legs"], rec["requested_offsets"]):
            i = leg["confirmed_row"]
            assert all(abs(samples[j]["offset"] - goal) <= 3 for j in (i - 1, i))
            assert samples[i]["key"] is None
            stops.append(
                dict(
                    goal=goal,
                    actual=samples[i]["offset"],
                    seconds=samples[i]["seconds"],
                )
            )
        assert (len(stops) == 2) == (rec["result"] == "both stops confirmed")
        t = rec["requested_offsets"][0]
        results[name] = dict(
            outcome=rec["result"],
            target=t,
            stops=stops,
            keys=sum(s["key"] is not None for s in samples),
            largest_excursion=max(abs(s["offset"]) for s in samples),
            final_offset=samples[-1]["offset"],
            seconds=samples[-1]["seconds"],
            samples=samples,
        )
        prior_end = rows[-1]["observed_ns"]
    return results


if __name__ == "__main__":
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        print(json.dumps(check(archive), indent=2))
