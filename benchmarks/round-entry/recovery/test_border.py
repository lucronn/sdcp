"""Replay a framed disc opening and its first reply from the contest camera."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


def packet(role, number):
    root = args.lab / "pairs" / ("discs-" + role)
    index = number // 4 - 1
    picture = json.loads((root / "pictures.json").read_bytes())[index]
    row = json.loads((root / "camera-requests.jsonl").read_text().splitlines()[index])
    assert row["frame"] == picture["frame"] == number and not row["history"]

    def jpeg(digest):
        data = (root / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    frames = [(t, jpeg(key)) for t, key in picture["recent"]]
    return Observation(frame=number, image=jpeg(picture["image"]), frames=frames,
                       held=picture["held"], elapsed_s=picture["seconds"], **row["fields"])


class FramedDiscs(unittest.TestCase):
    def setUp(self):
        self.opening = agent.game_thumbnail(packet("trial", 12).image, 512)

    def test_scaled_opening_placement_and_reply(self):
        opening = OTHER_DIAGONAL, DIAGONAL
        placed = place(*opening, 1 << 19)
        reply = place(*placed[::-1], 1 << 18)[::-1]
        for number, expected in ((20, opening), (28, placed), (40, reply)):
            obs = packet("proof", number)
            for width in (480, 512, 640):
                with self.subTest(frame=number, width=width):
                    reading = read_board(agent.game_thumbnail(obs.image, width))
                    self.assertIsNotNone(reading)
                    self.assertEqual(reading[0], expected)

    def test_play_after_start_release(self):
        player = agent.Agent()
        start, held, move = [player.step(packet("trial", f), tools(640, 400)) for f in (4, 8, 12)]
        self.assertEqual((start.tool, start.params), ("press_key", {"key": "Space"}))
        self.assertEqual(held.tool, "skip")
        self.assertEqual(move.tool, "click")
        x, y = move.params["x"], move.params["y"]
        self.assertTrue(any(abs(x - u) <= 2 and abs(y - v) <= 2
                            for u, v in ((167, 153), (125, 195), (251, 237), (209, 279))))

    def test_wait_until_reply(self):
        player = DiscPlayer("black")
        for frame, action in ((20, "click"), (24, "skip"), (28, "skip"),
                              (32, "skip"), (36, "skip"), (40, "click")):
            observed = packet("proof", frame)
            result, params = player.decide(observed, agent.game_thumbnail)
            self.assertEqual(result, action, frame)
            if frame == 20:
                self.assertAlmostEqual(params["x"], 167, delta=2)
                self.assertAlmostEqual(params["y"], 153, delta=2)

    def test_ring_alignment_through_bottom_row(self):
        # Move a full row of legal captures across the original camera grid.
        # Copy native pixels before resampling so each cell has its own rounding.
        source = agent.game_thumbnail(packet("trial", 12).image, 640)

        def cell(col, row):
            return 22 + 42 * col, 50 + 42 * row

        def patch(col, row):
            x, y = cell(col, row)
            return source.crop((x, y, x + 38, y + 38))

        empty, ring, white, black = patch(0, 0), patch(3, 2), patch(3, 3), patch(4, 3)
        clean = source.copy()
        for index in (19, 26, 27, 28, 35, 36, 37, 44):
            clean.paste(empty, cell(index % 8, index // 8))
        for width in (480, 512):
            opening = source.resize((width, width * 5 // 8), Image.Resampling.BILINEAR)
            _, box = read_board(opening)
            for row in range(8):
                with self.subTest(width=width, row=row):
                    step = 1 if row < 4 else -1
                    image = clean.copy()
                    for col in range(8):
                        image.paste(ring, cell(col, row))
                        image.paste(white, cell(col, row + step))
                        image.paste(black, cell(col, row + 2 * step))
                    board = (255 << (8 * (row + 2 * step)), 255 << (8 * (row + step)))
                    scaled = image.resize(opening.size, Image.Resampling.BILINEAR)
                    self.assertEqual(read_board(scaled, box), (board, box))
                    if row == 7:
                        image.paste(empty, cell(5, row))
                        damaged = image.resize(opening.size, Image.Resampling.BILINEAR)
                        self.assertIsNone(read_board(damaged, box))

    def test_wide_outer_band(self):
        self.opening.paste(self.opening.getpixel((120, 110)), (7, 35, 14, 311))
        self.assertIsNone(read_board(self.opening))

    def test_extra_divider(self):
        self.opening.paste((47, 15, 9), (23, 39, 25, 306))
        self.assertIsNone(read_board(self.opening))

    def test_damaged_disc(self):
        self.opening.paste((255, 30, 15), (157, 146, 177, 166))
        self.assertIsNone(read_board(self.opening))

    def test_missing_broken_or_filled_ring(self):
        surface = self.opening.getpixel((120, 110))
        for box, fill in (((124, 113, 143, 132), surface), ((124, 113, 134, 132), surface),
                          ((132, 121, 136, 125), (10, 10, 10))):
            with self.subTest(box=box):
                image = self.opening.copy()
                image.paste(fill, box)
                self.assertIsNone(read_board(image))

    def test_extra_ring(self):
        self.opening.paste(self.opening.crop((124, 113, 143, 132)), (57, 80))
        self.assertIsNone(read_board(self.opening))

    def test_two_boards(self):
        image = Image.new("RGB", (2 * self.opening.width, self.opening.height))
        image.paste(self.opening)
        image.paste(self.opening, (self.opening.width, 0))
        self.assertIsNone(read_board(image))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from disc_board import DIAGONAL, OTHER_DIAGONAL, DiscPlayer, place, read_board
    from gga.protocol import Observation, tools
    from PIL import Image

    result = unittest.main(argv=["border"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 10 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "disc_board.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
