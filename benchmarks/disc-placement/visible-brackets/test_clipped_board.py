from itertools import product
import unittest

import numpy as np
from PIL import Image, ImageDraw

from disc_board import DIAGONAL, FULL, OTHER_DIAGONAL, bits, legal, place
from clipped_board import (
    ClippedBoard,
    RAYS,
    after_click,
    choose_visible,
    flip_options,
    opening_grid,
    read_visible,
    saw_opponent,
)


def board_picture(black=OTHER_DIAGONAL, white=DIAGONAL, pitch=34):
    image = Image.new("RGB", (8 * pitch + 16, 8 * pitch + 16), "#a1a2a2")
    draw = ImageDraw.Draw(image)
    for n in range(64):
        r, c = divmod(n, 8)
        x, y = 8 + c * pitch, 8 + r * pitch
        draw.rectangle((x, y, x + pitch, y + pitch), fill="#217655", outline="#151515")
        if (black | white) & 1 << n:
            draw.ellipse(
                (x + 4, y + 4, x + pitch - 4, y + pitch - 4),
                fill="black" if black & 1 << n else "white",
            )
    return image


class ClippedBoardTests(unittest.TestCase):
    def test_clipped_on_opposite_edges_preserves_absolute_discs(self):
        im = board_picture()
        for rect in ((0, 0, 237, 247), (35, 48, im.width, im.height), (0, 0, im.width, 239)):
            picture = im.crop(rect)
            result = opening_grid(np.asarray(picture, dtype=np.int16))
            self.assertIsNotNone(result)
            _, (black, white, visible) = result
            self.assertEqual((black, white), (OTHER_DIAGONAL, DIAGONAL))
            self.assertLess(visible.bit_count(), 64)
            self.assertGreaterEqual(visible.bit_count(), 36)

    def test_no_grid_or_nonopening_never_establishes_a_side(self):
        self.assertIsNone(ClippedBoard.acquire(Image.new("RGB", (260, 250), "green"), "black"))
        im = board_picture(OTHER_DIAGONAL | (1 << 2)).crop((0, 0, 237, 247))
        self.assertIsNone(ClippedBoard.acquire(im, "black"))

    def test_unknown_closing_square_never_authorizes_a_move(self):
        # A black disc would close c1-b1-a1, but a1 is outside the camera.
        visible = FULL ^ 1
        self.assertEqual(choose_visible(0, 2, visible), 0)
        self.assertEqual(legal(1, 2), 4)

    def test_projected_ray_matches_all_completions_of_three_hidden_squares(self):
        _, line = RAYS[0][0]
        hidden = (1 << 1) | (1 << 3) | (1 << 6)
        visible = FULL ^ hidden
        mine, other = 1 << 5, (1 << 2) | (1 << 4)
        possible = set()
        for labels in product("BW.", repeat=3):
            own = mine | sum(1 << n for n, l in zip((1, 3, 6), labels) if l == "B")
            theirs = other | sum(1 << n for n, l in zip((1, 3, 6), labels) if l == "W")
            flipped = 0
            for bit in line:
                if bit & theirs:
                    flipped |= bit
                else:
                    if not bit & own:
                        flipped = 0
                    break
            possible.add((flipped & visible, bool(flipped)))
        self.assertEqual(flip_options(line, mine, other, visible), possible)

    def test_requires_a_visible_reply_or_a_forced_color_change(self):
        own, other = OTHER_DIAGONAL, DIAGONAL
        first = 1 << 19
        after = place(own, other, first)
        second = next(bits(legal(after[1], after[0])))
        theirs, mine = place(after[1], after[0], second)
        for visible in (FULL, FULL ^ second):
            possible = after_click(own & visible, other & visible, first, visible)
            self.assertFalse(
                saw_opponent(possible, (after[0] & visible, after[1] & visible), visible)
            )
            self.assertTrue(saw_opponent(possible, (mine & visible, theirs & visible), visible))
            self.assertFalse(
                saw_opponent(possible, (mine & visible, (theirs | 1) & visible), visible)
            )
        # A reply that changes no pictured disc is indistinguishable from a waiting opponent.
        self.assertFalse(saw_opponent({(4, 2)}, (4, 2), FULL ^ 1))

    def test_waits_on_repeated_camera_and_rejects_geometry_shift(self):
        im = board_picture().crop((0, 0, 237, 247))
        player = ClippedBoard.acquire(im, "black")
        self.assertEqual(player.decide((1, 1))[0], "click")
        self.assertEqual(player.decide((1, 1))[0], "skip")
        shifted = Image.new("RGB", im.size, "white")
        shifted.paste(im, (11, 0))
        player.observe(shifted)
        self.assertEqual(player.decide((1, 1))[0], "skip")

    def test_unreadable_visible_cell_withholds_whole_position(self):
        im = board_picture().crop((0, 0, 237, 247))
        grid, _ = opening_grid(np.asarray(im, dtype=np.int16))
        ImageDraw.Draw(im).rectangle((19, 19, 32, 32), fill="red")
        self.assertIsNone(read_visible(np.asarray(im, dtype=np.int16), grid))

    def test_painted_margin_hides_centers_inside_image_dimensions(self):
        im = board_picture().crop((0, 0, 239, 245))
        ImageDraw.Draw(im).rectangle((221, 0, 238, 244), fill="#a1a2a2")
        result = opening_grid(np.asarray(im, dtype=np.int16))
        self.assertIsNotNone(result)
        self.assertFalse(result[1][2] & (1 << 6))
