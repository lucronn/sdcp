from io import BytesIO
from types import SimpleNamespace
import unittest

import numpy as np
from PIL import Image, ImageDraw

from falling_blocks import BlockPlayer, nested_court, pile_below_falling_piece


KEYS = "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"


def scene(positions, row, pitch=12, viewport=(560, 400)):
    image = Image.new("RGB", viewport, "#f5f2ed")
    pen = ImageDraw.Draw(image)
    pen.rectangle((8, 8, image.width - 9, image.height - 9), outline="#181819", width=2)
    for left, top in positions:
        pen.rectangle(
            (left, top, left + 8 * pitch + 3, top + 16 * pitch + 3),
            outline="#242126",
            width=2,
        )
        for y in range(16 * pitch):
            pen.line(
                (left + 2, top + 2 + y, left + 8 * pitch + 1, top + 2 + y),
                fill=(175 + y % 25, 180 + y % 19, 220 + y % 18),
            )
        for x, y in ((2, row), (2, row + 1), (3, row + 1), (4, row + 1)):
            px, py = left + 2 + x * pitch, top + 2 + y * pitch
            pen.rectangle(
                (px, py, px + pitch - 1, py + pitch - 1),
                fill="#da382d",
                outline="#7a1519",
            )
    return image


def packet(im, epoch):
    raw = BytesIO()
    im.save(raw, format="JPEG", quality=90)
    return SimpleNamespace(
        image=raw.getvalue(), elapsed_s=epoch, frame=round(epoch * 20), last_action={}
    )


class NestedCourt(unittest.TestCase):
    def test_pitch_and_control_follow_the_observed_court(self):
        for location, pitch in [((54, 62), 12), ((225, 37), 17)]:
            player = BlockPlayer(KEYS)
            first = scene([location], 1, pitch)
            self.assertEqual(player.decide(packet(first, 0.2)), ("skip", {}))
            self.assertEqual(player.decide(packet(first, 0.4)), ("skip", {}))
            self.assertEqual(
                player.decide(packet(scene([location], 2, pitch), 0.6))[0], "press_key"
            )
            self.assertEqual((len(player.grid.xs), len(player.grid.ys)), (8, 16))

    def test_two_boards_and_empty_board_have_no_unique_piece(self):
        self.assertIsNone(nested_court(np.array(scene([(53, 45), (331, 57)], 1))))
        self.assertIsNone(nested_court(np.array(scene([], 1))))

    def test_sideways_motion_alone_cannot_claim_a_falling_court(self):
        player = BlockPlayer(KEYS)
        for i, pos in enumerate([(65, 43), (70, 43), (70, 43)]):
            self.assertEqual(
                player.decide(packet(scene([pos], 1), 0.2 * (i + 1))), ("skip", {})
            )
        self.assertIsNone(player.grid)

    def test_return_to_an_earlier_clock_discards_the_previous_picture(self):
        player = BlockPlayer(KEYS)
        player.decide(packet(scene([(54, 52)], 1), 1))
        self.assertEqual(player.decide(packet(scene([(54, 52)], 2), 0.2)), ("skip", {}))
        self.assertIsNone(player.grid)


class NewPieceAbovePile(unittest.TestCase):
    def test_a_lower_spawn_can_identify_the_settled_blocks(self):
        pile = {(0, 18), (0, 19), (1, 18), (1, 19)}
        bar = {(x, 1) for x in range(1, 5)}
        lower = {(x, 2) for x in range(1, 5)}
        self.assertEqual(pile_below_falling_piece(pile | bar, pile | lower), pile)
        for obs in (pile | bar, pile | {(x + 1, y) for x, y in lower}, bar | lower):
            self.assertIsNone(pile_below_falling_piece(pile | bar, obs))


class SquarePitch(unittest.TestCase):
    def test_outline_area_does_not_shorten_a_tall_board(self):
        from falling_blocks import nested_piece

        left, top, width, height = 14, 10, 302, 602
        image = Image.new("RGB", (352, 642), "#e3e3f1")
        draw = ImageDraw.Draw(image)
        for x, y in ((0, 5), (1, 5), (1, 4), (2, 4)):
            cx, cy = left + 15 + 30 * x, top + 15 + 30 * y
            draw.rectangle((cx - 16, cy - 16, cx + 16, cy + 16), fill="#16751b")
        found = nested_piece(np.asarray(image), (left, top, left + width, top + height))
        self.assertIsNotNone(found)
        grid, piece = found
        self.assertEqual((len(grid.xs), len(grid.ys)), (10, 20))
        self.assertEqual(piece, {(0, 5), (1, 5), (1, 4), (2, 4)})


class ImageFit(unittest.TestCase):
    def test_seven_pieces_at_three_sizes_and_different_columns(self):
        from falling_blocks import descended, nested_piece

        shapes = (
            ((0, 0), (1, 0), (2, 0), (3, 0)),
            ((0, 0), (1, 0), (0, 1), (1, 1)),
            ((1, 0), (0, 1), (1, 1), (2, 1)),
            ((0, 0), (0, 1), (0, 2), (1, 2)),
            ((1, 0), (1, 1), (1, 2), (0, 2)),
            ((1, 0), (2, 0), (0, 1), (1, 1)),
            ((0, 0), (1, 0), (1, 1), (2, 1)),
        )
        for size in (15, 23, 30):
            for i, shape in enumerate(shapes):
                left, top = 12, 12
                w, h = 10 * size, 20 * size
                x0 = 0 if i % 2 == 0 else 9 - max(x for x, y in shape)
                previous = None
                acquired = False
                for y0 in range(3, 11):
                    im = Image.new("RGB", (w + 28, h + 28), "#dadce9")
                    draw = ImageDraw.Draw(im)
                    expected = {(x0 + x, y0 + y) for x, y in shape}
                    for x, y in expected:
                        x1, y1 = left + 1 + x * size, top + 1 + y * size
                        draw.rectangle(
                            (
                                max(left + 1, x1 - 1),
                                y1 - 1,
                                min(left + w, x1 + size + 1),
                                y1 + size + 1,
                            ),
                            fill="#db731c",
                        )
                    current = nested_piece(
                        np.asarray(im), (left, top, left + w + 2, top + h + 2)
                    )
                    if descended(previous, current):
                        with self.subTest(pitch=size, shape=i, row=y0):
                            grid, cells = current
                            self.assertEqual((len(grid.xs), len(grid.ys)), (10, 20))
                            self.assertEqual(cells, expected)
                            acquired = True
                    previous = current
                with self.subTest(pitch=size, shape=i):
                    self.assertTrue(acquired)
