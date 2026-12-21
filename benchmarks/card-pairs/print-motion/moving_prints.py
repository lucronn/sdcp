"""Compare camera crops of white card prints that move slightly during a flip."""

from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "picture-reuse"))
from align_faces import aligned_icons


def ink_and_paper(crop):
    colored = np.ptp(crop, axis=2) > 25
    ink = crop.min(axis=2) > 220
    if colored.mean() <= 0.24 or not 0.06 < ink.mean() < 0.8:
        return None
    return ink, np.median(crop[colored], axis=0)


def ink_geometry(mask):
    image = Image.fromarray(mask).convert("L")
    # Each ink pixel can move up to two source pixels on either axis.
    nearby = np.asarray(image.filter(ImageFilter.MaxFilter(5))) > 0
    density = np.asarray(image.resize((8, 8), Image.Resampling.BOX), dtype=np.int32)
    return nearby, density


def moving_icons(first, second, center_native):
    if aligned_icons(first, second, center_native):
        return True
    if not center_native or first.shape != second.shape:
        return False
    one, two = ink_and_paper(first), ink_and_paper(second)
    if one is None or two is None:
        return False
    a, paper_a = one
    b, paper_b = two
    if np.max(np.abs(paper_a - paper_b)) > 12:
        return False
    area_a, area_b = a.sum(), b.sum()
    if min(area_a, area_b) < 0.88 * max(area_a, area_b):
        return False
    near_a, density_a = ink_geometry(a)
    near_b, density_b = ink_geometry(b)
    return bool(
        (a & near_b).sum() >= 0.97 * area_a
        and (b & near_a).sum() >= 0.97 * area_b
        and np.abs(density_a - density_b).sum() <= 0.10 * (density_a + density_b).sum()
    )
