"""Show the six original ship crops that bracket the first different steering input."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from movie import GOLD, GREY, LIME, WHITE, label, page


def draw_figure(mac, linux, output):
    result = json.loads((HERE / "result.json").read_bytes())
    card, draw = page("Three pixels changed the turn")
    positions = {
        name: result["recorded"][name]["positions"] for name in ("mac", "linux")
    }
    x_positions = (186, 438, 690)
    for x, seconds in zip(x_positions, result["game_seconds"], strict=True):
        label(draw, (x, 193), f"{seconds:.1f} s", 28, GREY, bold=True)
    label(draw, (956, 193), "Steer at 3.4 s", 26, GREY)
    with tarfile.open(mac, "r:gz") as left, tarfile.open(linux, "r:gz") as right:
        for platform, display, y, bundle in (
            ("mac", "Mac", 246, left),
            ("linux", "Linux", 432, right),
        ):
            keys = result["recorded"][platform]["keys"]
            assert keys in (["d"], ["s"])
            label(draw, (48, y + 42), display, 33, WHITE, bold=True)
            for i, x in enumerate(x_positions):
                key = result["pictures"][platform][i]
                source = bundle.extractfile("pictures/" + key + ".jpg").read()
                with Image.open(BytesIO(source)) as im:
                    scale = im.width / 200
                    cx = round(
                        (positions["mac"][i][0] + positions["linux"][i][0] + 1)
                        * scale
                        / 2
                    )
                    cy = round(
                        (positions["mac"][i][1] + positions["linux"][i][1] + 1)
                        * scale
                        / 2
                    )
                    crop = im.crop((cx - 106, cy - 53, cx + 106, cy + 53)).convert(
                        "RGB"
                    )
                    card.paste(crop, (x, y))
                label(
                    draw,
                    (x, y + 119),
                    f"Reader y = {positions[platform][i][1]}",
                    25,
                    GOLD if i == 1 else GREY,
                )
            label(
                draw,
                (956, y + 34),
                "Right" if keys == ["d"] else "Down",
                46,
                LIME,
                bold=True,
            )
    label(
        draw,
        (48, 648),
        "Each column uses the same crop on both hosts. The driver measures position on a 200-pixel-wide picture.",
        23,
        GREY,
    )
    card.save(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mac", type=Path)
    p.add_argument("linux", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    draw_figure(a.mac, a.linux, a.output)
