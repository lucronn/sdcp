"""Compare the candidate masks with independent RGB predicates over every color."""
from ctypes import create_string_buffer
import gc
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PIL import Image


def verify(runtime):
    sys.path.insert(0, str(runtime))
    import agent
    from change_scan import plane_reader, rgb_planes

    assert plane_reader() is not None
    green, blue = np.indices((256, 256), dtype=np.int16)
    raster = np.empty((256, 256, 3), dtype=np.uint8)
    raster[..., 1], raster[..., 2] = green, blue
    for red in range(256):
        raster[..., 0] = red
        picture = Image.fromarray(raster)
        masks = agent.race_colors(picture)
        bright = blue - red > 80
        purple = (blue - green > 52) & (red - green > 2)
        dark = (red < 65) & (green < 65) & (blue < 65)
        filled = bright | purple
        selected = (bright, filled | dark, filled, (red - green > 55) & (green - blue > 85),
                    ((green - red > 10) & (green - blue > 50)) | purple,
                    bright & (green - red > 40), (red - green > 42) & (green - blue > 65))
        for mask, truth in zip(masks, selected, strict=True):
            assert mask.tobytes() == (truth.astype(np.uint8) * 255).tobytes(), red
    # Exercise both the repeated-row shortcut and a non-vector-width tail.
    strip = Image.fromarray(np.tile(raster[:1, :37], (5, 1, 1)))
    accelerated = agent.race_colors(strip)
    with patch.object(agent.change_scan, "plane_reader", return_value=None):
        ordinary = agent.race_colors(strip)
    del strip
    gc.collect()
    assert [p.tobytes() for p in accelerated] == [p.tobytes() for p in ordinary]
    tables = agent.race_color_tables()
    with patch.object(agent.change_scan, "rgb_labels", side_effect=AssertionError("unexpected fallback")):
        assert agent.race_colors(Image.new("RGB", (4, 2), (0, 64, 255))).pickups.tobytes() == b"\xff" * 8
    assert rgb_planes(b"rgb", 1, 1, tables, b"") is None
    assert rgb_planes(b"rgb", 2, 1, tables, b"\x01") is None
    output = create_string_buffer(b"guard")
    assert not plane_reader()(b"rgb", 3, 1, 1, tables, len(tables), b"\x01", 1, output, 0)
    assert output.value == b"guard"
    print("16,777,216 RGB values × 7 predicates passed, including fallback, row reuse and output bounds")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
