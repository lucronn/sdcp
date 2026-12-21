"""Measure the grid estimates on the same original pictures used in the three start-only games."""

from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from score import Episode, HERE, read


def estimates():
    ids = read(HERE / "identity.json")
    out = {}
    for case, first_center in (("A", 512), ("B", 400), ("C", 480)):
        folder = (
            HERE.parent / "blocks-trial"
            if case == "A"
            else HERE / (case + "-start-only")
        )
        run = Episode(folder, ids["start_only"])
        # Inner court walls sampled at the center of their visible border.
        left, top, right, bottom = first_center - 16, 69, first_center + 286, 670
        w, h = right - left, bottom - top
        inset = max(3, round(w * 0.012))
        step = max(1, w // 100)
        xx = np.arange(left + inset, right - inset, step)
        yy = np.arange(top + inset, bottom - inset, step)
        samples = []
        for tick in (28, 40, 52):
            key = run.by_frame[tick]
            with Image.open(BytesIO(run.images[key])) as image:
                a = np.asarray(image.convert("RGB"), dtype=np.int16)
            field = a[yy[:, None], xx]
            bg = np.median(field.reshape(-1, 3), axis=0).astype(np.int16)
            ink = np.abs(field - bg).max(axis=2) > 65
            area = int(ink.sum()) * step**2
            pitch = (area / 4) ** 0.5
            cols = round(w / pitch)

            def fit(cols, rows):
                xs = left + ((np.arange(cols) + 0.5) * w / cols).astype(int)
                ys = top + ((np.arange(rows) + 0.5) * h / rows).astype(int)
                centers = np.abs(a[ys[:, None], xs] - bg).max(axis=2) > 65
                projected = centers[
                    ((yy - top) * rows // h)[:, None], (xx - left) * cols // w
                ]
                return dict(
                    columns=cols,
                    rows=rows,
                    colored_centers=int(centers.sum()),
                    overlap=round(
                        float((ink & projected).sum() / (ink | projected).sum()), 3
                    ),
                )

            samples.append(
                dict(
                    seconds=tick / 20,
                    picture=key,
                    estimated_pitch=round(pitch, 3),
                    first_reader=fit(cols, round(h / pitch)),
                    revised=fit(cols, round(h * cols / w)),
                    observed_court=fit(10, 20),
                )
            )
        out[case] = samples
    return out


if __name__ == "__main__":
    rows = estimates()
    if "--check" in sys.argv:
        assert rows == read(HERE / "grid-evidence.json")
    print(json.dumps(rows, indent=2))
