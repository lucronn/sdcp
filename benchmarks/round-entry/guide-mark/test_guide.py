"""Check guide readings from independent JPEGs in the installed player."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw


PAPER = (235, 235, 235)
BLUE = (45, 83, 189)
TINT = (140, 159, 212)
PIVOT = (320, 200)
PITCH = 24
SETTLED = {
    (0, 0): (74, 74, 74), (0, 1): (37, 135, 89), (0, 2): (202, 43, 61),
    (1, 0): (202, 43, 61), (2, 0): BLUE,
}
FLAT = (7, 5)
FULL = (8, 8)


def picture(axis, *, opening=FLAT, position=(-5, 2), extra=None, broken=False, guide=True):
    # Coordinates and opening sizes are along the guide first, then across it.
    screen = Image.new("RGB", (640, 400), PAPER)
    draw = ImageDraw.Draw(screen)

    def rectangle(cell, size, color, offset=(0, 0)):
        along, across = (k * PITCH + d for k, d in zip(cell, offset))
        x, y = (along, across) if axis == 0 else (across, along)
        w, h = size if axis == 0 else size[::-1]
        left, top = PIVOT[0] + x - w // 2, PIVOT[1] + y - h // 2
        draw.rectangle((left, top, left + w - 1, top + h - 1), fill=color)

    def ring(cell, color, hole):
        rectangle(cell, (PITCH, PITCH), color)
        rectangle(cell, hole, TINT if guide and cell[1] == 2 else PAPER)

    if guide:
        rectangle((0, 2), (336, 8), TINT)
    for cell, color in SETTLED.items():
        ring(cell, color, FULL)
    ring(position, BLUE, opening)
    if broken:
        # Keep the opening bright but give one side of its rim a different ink.
        rectangle(position, (7, 10), (115, 39, 115), offset=(8, 0))
    if extra is not None:
        ring(extra, BLUE, FLAT)
    out = BytesIO()
    screen.save(out, format="JPEG", quality=95, subsampling=0)
    return out.getvalue()


def check_board(board, axis, name):
    assert board is not None and board.axis == axis, name
    assert abs(board.pitch - PITCH) <= 1, name
    expected = (200, 248) if axis == 0 else (368, 80)
    assert max(abs(a - b) for a, b in zip(board.incoming, expected)) <= 1, name
    assert max(abs(a - b) for a, b in zip(board.ink, BLUE)) <= 5, name
    grid = board.grid(PIVOT)
    cells = {p if axis == 0 else p[::-1] for p in SETTLED}
    assert grid is not None and grid.keys() == cells, name


def checks(read):
    passed = []
    for axis, direction in enumerate(("horizontal", "vertical")):
        for case, tracking, options in (
            ("ordinary", False, {"opening": FULL}),
            ("flattened", True, {}),
            ("strict_preferred", True, {"opening": FULL, "extra": (5, 2)}),
            ("settled_stays_strict", True, {"opening": FULL, "extra": (1, 2)}),
        ):
            name = f"{direction}.{case}"
            check_board(read(picture(axis, **options), tracking=tracking), axis, name)
            passed.append(name)
        for case, tracking, options in (
            ("before_tracking", False, {}),
            ("short_along", True, {"opening": (5, 7)}),
            ("thin_across", True, {"opening": (7, 4)}),
            ("off_guide", True, {"position": (-5, 1)}),
            ("ambiguous", True, {"extra": (5, 2)}),
            ("broken_rim", True, {"broken": True}),
            ("adjacent", True, {"position": (-1, 2)}),
            ("missing_guide", True, {"guide": False}),
        ):
            name = f"{direction}.{case}"
            assert read(picture(axis, **options), tracking=tracking) is None, name
            passed.append(name)
    return passed


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga import protocol

    assert Path(agent.__file__).resolve().parent == args.modules
    assert Path(protocol.__file__).resolve().parents[1] == args.kit
    passed = checks(agent.RingBoard.read)
    print(json.dumps(dict(tests=len(passed), names=passed,
                          agent=sha256(Path(agent.__file__).read_bytes()).hexdigest()), sort_keys=True))
