"""Check disc registration and move confirmation on independently drawn boards."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


OPENING = {(3, 4): "black", (4, 3): "black", (3, 3): "white", (4, 4): "white"}
CAPTURES = ((2, 3), (3, 2), (4, 5), (5, 4))


def picture(pitch=26, origin=(33, 41), border=(9, 12, 14, 11), *, field="#3595c9",
            pieces=OPENING, dots=False, seams=range(1, 8), size=(360, 310)):
    image = Image.new("RGB", size, "#313131")
    draw = ImageDraw.Draw(image)
    x, y = origin
    left, top, right, bottom = border
    side = pitch * 8
    draw.rectangle((x - left, y - top, x + side + right - 1, y + side + bottom - 1), "#842e61")
    draw.rectangle((x, y, x + side - 1, y + side - 1), field)
    for index in seams:
        distance = index * pitch
        draw.line((x + distance, y, x + distance, y + side - 1), "#181818", width=2)
        draw.line((x, y + distance, x + side - 1, y + distance), "#181818", width=2)
    for row, col in list(pieces) + (list(CAPTURES) if dots else []):
        center = (x + (col + .5) * pitch, y + (row + .5) * pitch)
        radius = .34 if (row, col) in pieces else .065
        draw.circle(center, radius * pitch, pieces.get((row, col), "#303030"))
    return image


def observation(image):
    data = BytesIO()
    image.save(data, "JPEG", quality=93)
    return Observation(image=data.getvalue(), frame=12, elapsed_s=.6,
                       info=dict(width=image.width, height=image.height))


class DiscGrid(unittest.TestCase):
    def test_borders_and_offsets(self):
        for pitch, origin, border, field in (
            (19, (70, 18), (10, 5, 5, 10), "#5ab747"),
            (26, (33, 41), (9, 12, 14, 11), "#3595c9"),
            (31, (46, 39), (3, 15, 27, 14), "#c77923"),
            (24, (63, 28), (6, 8, 23, 2), "#459db7"),
        ):
            with self.subTest(pitch=pitch):
                image = picture(pitch, origin, border, field=field)
                self.assertEqual(read_board(image), ((OTHER_DIAGONAL, DIAGONAL), (*origin, pitch * 8, pitch * 8)))

    def test_existing_borderless_reading(self):
        image = picture(border=(0, 0, 0, 0), seams=())
        self.assertEqual(read_board(image), ((OTHER_DIAGONAL, DIAGONAL), (33, 41, 208, 208)))

    def test_jpeg_moves_and_confirmation(self):
        pitch, x, y = 43, 136, 45
        image = picture(pitch, (x, y), (16, 21, 14, 9), dots=True, size=(720, 450))
        player = DiscPlayer("black")
        tool, params = player.decide(observation(image), game_thumbnail)
        self.assertEqual(tool, "click")
        col, row = (params["x"] - x) // pitch, (params["y"] - y) // pitch
        self.assertIn((row, col), CAPTURES)
        self.assertAlmostEqual(params["x"], x + (col + .5) * pitch, delta=3)
        self.assertAlmostEqual(params["y"], y + (row + .5) * pitch, delta=3)
        ImageDraw.Draw(image).rectangle((5, 5, 18, 18), "white")
        self.assertEqual(player.decide(observation(image), game_thumbnail), ("skip", {}))

    def test_unconfirmed_turn(self):
        extra = {**OPENING, (7, 0): "white"}
        for side, pieces in (("white", OPENING), ("black", extra)):
            player = DiscPlayer(side)
            self.assertEqual(player.decide(observation(picture(pieces=pieces)), game_thumbnail), ("skip", {}))
            self.assertIsNotNone(player.reading)

    def test_opponent_must_flip(self):
        player = DiscPlayer("white")
        placed = {**OPENING, (2, 3): "black"}
        for pieces in (OPENING, placed):
            self.assertEqual(player.decide(observation(picture(pieces=pieces)), game_thumbnail), ("skip", {}))
        flipped = {**placed, (3, 3): "black"}
        tool, params = player.decide(observation(picture(pieces=flipped)), game_thumbnail)
        self.assertEqual(tool, "click")
        row, col = (params["y"] - 41) // 26, (params["x"] - 33) // 26
        self.assertIn((row, col), ((2, 2), (2, 4), (4, 2)))

    def test_two_boards(self):
        image = picture(pitch=19, size=(214, 228))
        self.assertIsNotNone(read_board(image))
        pair = Image.new("RGB", (2 * image.width, image.height))
        pair.paste(image)
        pair.paste(image, (image.width, 0))
        self.assertIsNone(read_board(pair))

    def test_ambiguous_or_damaged_cells(self):
        for image in (picture(field="#5b5b2a"), picture(pieces={**OPENING, (0, 1): "#ff00ff"})):
            self.assertIsNone(read_board(image))
        image = picture()
        ImageDraw.Draw(image).rectangle((34, 42, 56, 65), "#842e61")
        self.assertIsNone(read_board(image))

    def test_incomplete_grid(self):
        self.assertIsNone(read_board(picture(seams=())))
        self.assertIsNone(read_board(picture(seams=(1, 2, 4, 5, 6, 7))))
        self.assertIsNone(read_board(picture(seams=(1, 2, 3, 4.4, 5, 6, 7))))
        self.assertIsNone(read_board(picture().crop((0, 0, 360, 227))))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from agent import game_thumbnail
    from disc_board import DIAGONAL, OTHER_DIAGONAL, DiscPlayer, read_board
    from gga.protocol import Observation

    result = unittest.main(argv=["grid"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    hashes = {name: sha256((args.modules / name).read_bytes()).hexdigest()
              for name in ("agent.py", "disc_board.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=hashes, tests=result.testsRun, passed=True), indent=2), file=stream)
