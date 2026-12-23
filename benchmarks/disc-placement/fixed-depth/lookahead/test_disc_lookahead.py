import ctypes
from random import Random
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw
from disc_board import DIAGONAL, OTHER_DIAGONAL, bits, choose, legal, native_chooser, place, read_cells


def native(own, other, limit):
    depth, nodes = ctypes.c_int(), ctypes.c_uint()
    move = native_chooser()(own, other, limit, ctypes.byref(depth), ctypes.byref(nodes))
    return move, depth.value, nodes.value


def final_margin(own, other):
    options = legal(own, other)
    if not options:
        if legal(other, own):
            return -final_margin(other, own)
        return own.bit_count() - other.bit_count()
    values = []
    for move in bits(options):
        mine, theirs = place(own, other, move)
        values.append(-final_margin(theirs, mine))
    return max(values)


class TestDiscLookahead(unittest.TestCase):
    def test_small_offset_discs_need_two_rings_of_evidence(self):
        image = Image.new("RGB", (416, 416), (0, 136, 0))
        pen = ImageDraw.Draw(image)
        for square in (27, 28, 35, 36):
            row, col = divmod(square, 8)
            x, y = 52*col+26, 52*row+30
            color = "white" if square in (27, 36) else "black"
            pen.ellipse((x-9, y-9, x+9, y+9), fill=color)
        # An isolated speck cannot supply a disc. A conflicting color with
        # substantial coverage must make the board unreadable.
        pen.point((26, 26), fill="black")
        read = lambda: read_cells(np.asarray(image, dtype=np.int16), (0, 0, 416, 416))
        self.assertEqual(read(), (OTHER_DIAGONAL, DIAGONAL))
        pen.rectangle((177, 178, 191, 190), fill="red")
        self.assertIsNone(read())

    def test_completed_depth_at_a_known_turn(self):
        board = "WWWWWWWWBWBWBWWWBWWWWWBWBWWWWBBWBWWWBBBWBWWBB.BB.WWWWW....BW...."
        black, white = [sum(1 << i for i, piece in enumerate(board) if piece == side) for side in "BW"]
        move, depth, nodes = native(black, white, 45000)
        self.assertIn(move, (1 << 61, 1 << 62))
        self.assertEqual(depth, 10)
        self.assertLessEqual(nodes, 45000)

    def test_finished_iteration_survives_an_interrupted_search(self):
        own, other = DIAGONAL, OTHER_DIAGONAL
        self.assertEqual(native(own, other, 0), (0, 0, 0))
        prior, _, _ = native(own, other, 1)
        for budget in (5, 7, 13, 64, 160):
            move, depth, nodes = native(own, other, budget)
            self.assertTrue(move & legal(own, other))
            self.assertLessEqual(nodes, budget)
            self.assertEqual(native(own, other, budget), (move, depth, nodes))
            if depth == 1:
                self.assertEqual(move, prior)
            prior = move

    def test_exact_late_choices_across_generated_games(self):
        checked = 0
        for seed in range(12):
            rng = Random(seed)
            own, other = DIAGONAL, OTHER_DIAGONAL
            while (own | other).bit_count() < 58:
                options = list(bits(legal(own, other)))
                if not options:
                    own, other = other, own
                    if not legal(own, other):
                        break
                    continue
                mine, theirs = place(own, other, rng.choice(options))
                own, other = theirs, mine
            if legal(own, other).bit_count() < 2:
                continue
            move, depth, nodes = native(own, other, 45000)
            self.assertEqual(depth, 64 - (own | other).bit_count())
            self.assertLessEqual(nodes, 45000)
            mine, theirs = place(own, other, move)
            self.assertEqual(-final_margin(theirs, mine), final_margin(own, other))
            checked += 1
        self.assertGreaterEqual(checked, 8)

    def test_portable_and_invalid_helper_output(self):
        own, other = DIAGONAL, OTHER_DIAGONAL
        with patch("disc_board.native_chooser", return_value=None):
            reference = choose(own, other)
        for invalid in (0, 1, legal(own, other)):
            with patch("disc_board.native_chooser", return_value=lambda *args: invalid):
                self.assertEqual(choose(own, other), reference)
