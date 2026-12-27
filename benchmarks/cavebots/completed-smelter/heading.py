"""Read the full-health smelter heading in an explicitly selected tooltip."""
from hashlib import sha256

import numpy as np

TEXT = "Smelter [HP: 100%] "
REFERENCE_HASH = "0f67c146b59d8be9fb70fc1ddce84aa801022197d5c04d4b3f93f9ae67eef3af"
WIDTH = 8 * len(TEXT)
PRINTED = np.array([letter != " " for letter in TEXT])


def strip(view, point):
    x, y = point
    rect = (x + 4, y + 30, x + 4 + WIDTH + 6, y + 49)
    if rect[0] < 0 or rect[1] < 0 or rect[2] > view.width or rect[3] > view.height:
        return None
    rgb = np.asarray(view.crop(rect), dtype=np.float32)
    cyan = np.minimum(rgb[:, :, 1], rgb[:, :, 2])
    back = np.minimum(cyan[:2].mean(axis=0), cyan[-2:].mean(axis=0))
    return np.maximum(0, cyan - back)


def characters(patch):
    cells = patch.reshape(13, len(TEXT), 8).transpose(1, 0, 2)
    centered = cells - cells.mean(axis=(1, 2), keepdims=True)
    lengths = np.sqrt(np.square(centered).sum(axis=(1, 2)))
    return centered / np.maximum(lengths[:, None, None], 1), lengths / np.sqrt(13 * 8)


class SmelterHeading:
    def __init__(self, calibration_photo):
        from agent import cave_image
        if sha256(calibration_photo).hexdigest() != REFERENCE_HASH:
            raise ValueError("The calibration image differs from the registered August payment.")
        reference = strip(cave_image(calibration_photo, bands=True), (278, 82))
        self.glyphs, _ = characters(reference[2:15, 3:3 + WIDTH])

    def visible(self, view, point):
        tones = strip(view, point)
        if tones is None:
            return False
        for dy in range(6):
            for dx in range(7):
                glyphs, contrast = characters(tones[dy:dy + 13, dx:dx + WIDTH])
                quality = (glyphs * self.glyphs).sum(axis=(1, 2))[PRINTED]
                if (quality.mean() >= .92 and quality.min() >= .80 and
                        contrast[PRINTED].min() >= 14 and contrast[~PRINTED].max() <= 14):
                    return True
        return False


def smelter_offer(view, hover, resources):
    from agent import cave_tooltip, CAVE_SITE, CAVE_RECIPES
    return (all(v is not None and v >= need for v, need in zip(resources, (3, 2, 5), strict=True))
            and cave_tooltip(view, hover, (8, 34), CAVE_SITE) == "site"
            and cave_tooltip(view, hover, (64, 56), CAVE_RECIPES) == "smelter")
