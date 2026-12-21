import unittest
from PIL import Image

from agent import FlightShieldReadings, white_pixels


class ShieldRecheckTest(unittest.TestCase):
    point = (10, 10)

    def setUp(self):
        self.reader = FlightShieldReadings()
        self.board = Image.new('RGB', (22, 22), (38, 38, 38))
        self.board.paste((220, 220, 220), (10, 10, 12, 12))

    def see(self, strict, *, board=None, consecutive=True, verified=True):
        board = self.board if board is None else board
        points = {self.point} if strict else set()
        return self.reader.observe(points, board, white_pixels(*board.split()), consecutive, verified)

    def prime(self):
        self.assertEqual(self.see(True), set())
        self.assertEqual(self.see(True), {self.point})

    def test_one_peripheral_color_rejection_and_regular_reacquisition(self):
        self.prime()
        board = self.board.copy()
        board.putpixel((9, 9), (0, 255, 0))
        self.assertEqual(self.see(False, board=board), {self.point})
        self.assertEqual(self.see(True), {self.point})
        self.assertEqual(self.see(False), set())

    def test_a_second_rejection_cannot_reuse_the_old_picture(self):
        self.prime()
        self.assertEqual(self.see(False), {self.point})
        self.assertEqual(self.see(False), set())

    def test_missing_evidence_or_changed_current_pixels_cancel_the_recheck(self):
        for key in ('shape', 'bright color', 'cadence', 'receipt'):
            with self.subTest(key=key):
                self.reader = FlightShieldReadings()
                self.prime()
                board = self.board.copy()
                if key == 'shape':
                    board.putpixel(self.point, (38, 38, 38))
                if key == 'bright color':
                    board.putpixel(self.point, (237, 220, 220))
                self.assertFalse(self.see(False, board=board, consecutive=key != 'cadence',
                                          verified=key != 'receipt'))
                self.assertFalse(self.see(True))
