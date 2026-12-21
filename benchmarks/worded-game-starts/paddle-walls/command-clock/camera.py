"""Fit the independent referee to the two painted rails in the opening JPEG."""

from dataclasses import dataclass
from itertools import groupby

import numpy as np
from PIL import Image


def runs(mask):
    result = []
    for matched, group in groupby(enumerate(mask), key=lambda p: bool(p[1])):
        if matched:
            xs = [i for i, _ in group]
            if len(xs) >= 3:
                result.append((xs[0], xs[-1]))
    return result


@dataclass(frozen=True)
class RailCamera:
    left: float
    right: float
    top: int
    bottom: int

    @classmethod
    def read(cls, original):
        pixels = np.asarray(original.convert("RGB"))
        ys = np.rint(np.linspace(0.365, 0.521, 7) * original.height).astype(int)
        strips = runs(pixels[ys].max(axis=(0, 2)) < 95)
        if len(strips) != 2:
            raise ValueError("Opening must show two continuous dark rails")
        (l, r), (u, v) = strips
        if abs((r - l) - (v - u)) > 1 or u - r < 12 * (r - l):
            raise ValueError("Incompatible pictured rail widths")
        centers = [(l + r) / 2, (u + v) / 2]
        heights = []
        for x in centers:
            spans = [
                (a, b)
                for a, b in runs(pixels[:, round(x)].max(axis=1) < 95)
                if a < ys[0] and b > ys[-1]
            ]
            if len(spans) != 1:
                raise ValueError("Missing rail ends in opening photograph")
            heights.append(spans[0])
        if heights[0] != heights[1]:
            raise ValueError("Vertical rail ends disagree")
        camera = cls(*centers, *heights[0])
        if abs(camera.scale - (camera.bottom - camera.top) / (432 - 54)) > 0.003:
            raise ValueError("Horizontal and vertical court scales disagree")
        return camera

    @property
    def scale(self):
        return (self.right - self.left) / (729 - 295)

    def apply(self, image):
        scale = self.scale
        # PIL transforms pixel centers. On A–D this is exactly the original integer crop.
        tx = self.left + 0.5 - scale * (295 + 0.5)
        ty = self.top + 0.5 - scale * (54 + 0.5)
        return image.transform(
            (1024, 768),
            Image.Transform.AFFINE,
            (scale, 0, tx, 0, scale, ty),
            resample=Image.Resampling.NEAREST,
        ).convert("RGB")

    def receipt(self):
        return dict(
            rail_centers=[self.left, self.right],
            rail_span_y=[self.top, self.bottom],
            native_pixels_per_reference_pixel=self.scale,
        )
