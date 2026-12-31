"""Exercise a learned pivot on synthetic JPEGs and ambiguous grid junctions."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw


CENTER = (320, 200)
PITCH = 24
PAPER, TINT = (235, 235, 235), (140, 159, 212)
GRAY, BLUE, RED = (74, 74, 74), (45, 83, 189), (202, 43, 61)
PIVOT = {(0, 0): GRAY}
PAIR = PIVOT | {(1, 0): BLUE}
ROW = PAIR | {(2, 0): BLUE}
BEFORE = ROW | {(0, -1): RED, (1, -1): RED, (2, -1): RED}
AFTER = {(-y, x): color for (x, y), color in BEFORE.items()}


def point(axis, u, v):
    x, y = (u, v) if axis == 0 else (v, u)
    return CENTER[0] + int(PITCH * x), CENTER[1] + int(PITCH * y)


def picture(axis, cells, *, markers=((-5, 1),), guide=True, opening=(8, 8)):
    image = Image.new("RGB", (640, 400), PAPER)
    draw = ImageDraw.Draw(image)

    def box(cell, size, fill):
        x, y = point(axis, *cell)
        w, h = size if axis == 0 else size[::-1]
        left, top = x - w // 2, y - h // 2
        draw.rectangle((left, top, left + w - 1, top + h - 1), fill)

    if guide:
        box((0, 1), (336, 8), TINT)
    for cell, color in cells.items():
        box(cell, (PITCH, PITCH), color)
        box(cell, (8, 8), TINT if guide and cell[1] == 1 else PAPER)
    for cell in markers:
        box(cell, (PITCH, PITCH), BLUE)
        box(cell, opening, TINT if guide and cell[1] == 1 else PAPER)
    jpeg = BytesIO()
    image.save(jpeg, format="JPEG", quality=95, subsampling=0)
    return jpeg.getvalue()


def checks(axis, read, learn):
    before = read(picture(axis, BEFORE))
    after = read(picture(axis, AFTER))
    fit = learn(before, after)
    assert fit and fit.center == CENTER and fit.pitch == PITCH
    assert fit.direction == (1 if axis == 0 else -1) and fit.reach == 5
    assert max(abs(a - b) for a, b in zip(fit.pivot_ink, GRAY)) <= 5
    # One turn puts the blue row in the path of the incoming blue ring.
    assert fit.choose(before) == 1 and fit.choose(after) == 0
    yield "learned_turn"

    for cells, decision in ((PIVOT, 0), (PAIR, 1), (ROW, 1)):
        jpeg = picture(axis, cells)
        assert read(jpeg) is None and read(jpeg, before.incoming) is None
        yield f"strict_{len(cells)}"
        scene = read(jpeg, turn=fit)
        assert scene and scene.axis == axis and scene.incoming == point(axis, -5, 1)
        assert scene.pieces.keys() == {point(axis, *cell) for cell in cells}
        assert scene.pitch == PITCH and fit.choose(scene) == decision
        yield f"recovered_{len(cells)}"

    wrong_scale = fit._replace(pitch=2 * PITCH)
    assert read(picture(axis, PIVOT), turn=wrong_scale) is None
    yield "wrong_scale"

    for name, cells, options in (
        ("translated", {(1, 0): GRAY, (2, 0): BLUE}, {}),
        ("wrong_pigment", {(0, 0): RED}, {}),
        ("disconnected", PIVOT | {(2, 0): RED}, {}),
        ("off_grid", PIVOT | {(1.5, 0): RED}, {}),
        ("no_marker", PAIR, {"markers": ()}),
        ("two_markers", PAIR, {"markers": ((-5, 1), (5, 1))}),
        ("touching", PIVOT | {(0, 1): BLUE}, {"markers": ((-1, 1),)}),
        ("off_guide", PAIR, {"markers": ((-5, 2),)}),
        ("missing_guide", PAIR, {"guide": False}),
        ("flat_marker", PAIR, {"opening": (7, 5)}),
    ):
        assert read(picture(axis, cells, **options), turn=fit) is None, name
        yield name

    # Start from the measured rings and introduce a detection at the junction.
    dot = point(axis, 0.5, -0.5)
    pieces = before.pieces | {dot: RED}
    junction = before._replace(pieces=pieces)
    assert junction.grid(fit.center) is None
    assert learn(junction, after) is None
    assert fit.choose(junction) == 1
    yield "surrounded_dot"

    unsupported = pieces.copy()
    del unsupported[point(axis, 0, -1)]
    for name, invalid in (
        ("missing_corner", unsupported),
        ("two_dots", pieces | {point(axis, 1.5, -0.5): BLUE}),
        ("wrong_pivot", pieces | {CENTER: BLUE}),
        ("off_midpoint", before.pieces | {point(axis, 0.5, 0): RED}),
    ):
        assert fit.choose(before._replace(pieces=invalid)) is None, name
        yield name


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
    names = [f"{direction}.{case}" for axis, direction in enumerate(("horizontal", "vertical"))
             for case in checks(axis, agent.RingBoard.read, agent.BoardTurn.learn)]
    print(json.dumps(dict(tests=len(names), names=names,
                          agent=sha256(Path(agent.__file__).read_bytes()).hexdigest()), sort_keys=True))
