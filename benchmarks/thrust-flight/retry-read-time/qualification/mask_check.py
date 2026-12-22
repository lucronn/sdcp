"""Compare ordered native boxes with the portable trace on whole-camera masks."""

from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from read_pictures import boundaries


def check(checkout):
    sys.path.insert(0, str(checkout))
    import agent
    import mask_windows

    assert Path(mask_windows.__file__).parent == checkout
    boundaries(mask_windows)
    rng = Random(121)
    outcomes = []
    for size in ((800, 600), (1024, 468), (468, 1024), (601, 793)):
        width, height = size
        for style in ("empty", "edges", "random", "stripes", "overflow"):
            im = Image.new("L", size)
            draw = ImageDraw.Draw(im)
            if style == "edges":
                draw.rectangle((0, 0, width - 1, height - 1), outline=255)
                draw.line((0, height - 1, width - 1, 0), fill=255)
                draw.rectangle((width // 2, 0, width // 2 + 2, height // 2), fill=255)
            elif style == "random":
                for _ in range(330):
                    x, y = rng.randrange(width), rng.randrange(height)
                    draw.rectangle(
                        (x, y, x + rng.randrange(21), y + rng.randrange(21)),
                        fill=rng.choice((1, 255, 255)),
                    )
            elif style == "stripes":
                for x in range(0, width, 2):
                    draw.line((x, 0, x, height - 1), fill=255)
            elif style == "overflow":
                for y in (0, 2, 4):
                    for x in range(0, width, 2):
                        draw.point((x, y), fill=255)
            raw = im.tobytes()
            portable = agent.portable_component_boxes(raw, width, height)
            native = mask_windows.trace_components(raw, width, height, 255)
            if len(portable) > 512:
                assert native is None
                filtered = [
                    tuple(box)
                    for box in portable
                    if box[3] - box[1] >= 2 and box[2] - box[0] >= 2
                ]
                assert agent.component_boxes(im) == filtered
            else:
                assert native == [tuple(box) for box in portable]
            outcomes.append(
                {
                    "size": list(size),
                    "case": style,
                    "boxes": len(portable),
                    "fallback": native is None,
                    "image": sha256(raw).hexdigest(),
                }
            )
    return outcomes


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve()), indent=2))
