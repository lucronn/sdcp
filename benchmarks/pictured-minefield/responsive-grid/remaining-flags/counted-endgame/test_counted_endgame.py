"""Check the endgame against visible numbers, ambiguous boards and a real label."""
from base64 import b64decode
from itertools import combinations
import unittest
from zlib import decompress

import numpy as np

import minefield as field


class CountedEndgameTests(unittest.TestCase):
    def test_counter_distinguishes_two_locally_possible_endings(self):
        covered = field.COVERED
        board = (covered, 1, covered, 1, covered)
        self.assertEqual(field.forced_squares(board, 5), (set(), set()))
        self.assertEqual(field.counted_safe_square(board, 5, set(), 1), 0)
        self.assertEqual(field.counted_safe_square(board, 5, set(), 2), 2)

    def test_unknown_conflicting_ambiguous_and_oversized_positions(self):
        c = field.COVERED
        for board, width, mines, total in (
            ((c, 1, c), 3, set(), 1),
            ((c, 2, c), 3, set(), 1),
            ((c, 1, c), 3, {1}, 1),
            ((c, 1, field.UNREAD), 3, set(), 1),
            ((c, c), 0, set(), 1),
            ((c,)*13, 13, set(), 0),
        ):
            with self.subTest(board=board, mines=mines, total=total):
                self.assertIsNone(field.counted_safe_square(board, width, mines, total))

    def test_every_accepted_target_is_safe_on_small_realizable_fields(self):
        width = 3
        cells = set(range(6))
        for mines in combinations(cells, 2):
            mines = set(mines)
            others = sorted(cells - mines)
            for shown in combinations(others, 2):
                board = tuple(len(mines & field.adjacent(i, width, 2)) if i in shown else field.COVERED
                              for i in range(6))
                certain, known = field.forced_squares(board, width)
                picked = field.counted_safe_square(board, width, known, len(mines))
                if picked is not None:
                    self.assertNotIn(picked, mines)
                    self.assertNotIn(picked, shown)

    def test_camera_label_requires_the_full_wording(self):
        # Thresholded opening footer from the Mac comparison. Board limits are
        # shifted into this small camera crop; they are never sent to the entrant.
        packed = decompress(b64decode(FOOTER))
        bits = np.unpackbits(np.frombuffer(packed, dtype=np.uint8)).reshape(64, 464)[:, :459]
        gray = np.where(bits, 12, 220).astype(np.int16)
        grid = field.Grid((0, 44, 88), (-44, 0))
        self.assertEqual(field.flag_balance(gray, grid), 20)
        gray[:, 134:146] = 220
        self.assertIsNone(field.flag_balance(gray, grid))


FOOTER = (
    'eNrt1DFugzAUAFBTRyVDFFYGFK7gMUNVruIjeK9UUDN07FV6gA4/crdewlEPULoxIFx/bFNIQtMxg79kxQI//'
    'P1th5AQIUKEuLagynU2pt3bLtB/wOUgC9PKBfbiOoHLM2rgvmuauu3ldq0mo+LqVEYfEwm9XKSZfRi19lXuPz'
    'T+AgCn1Yo/oszcnCRLhZWdHZR6OU7lHXiuim+NUsddUa9xZMpsGs9ulHC/3VgSnolSvqD83LVFnZiHWyej+Ej'
    'q9le2hBNxkE9GRnsw60TJnCRG5jiPr4XWMJZJDRIGidkKLxMrI3VGmmzzGvYdSg22tkR5uXFlhzPZAuFbBlCi'
    'fHW7EoGXd0fnTNcTydhBUpQVsdnSyu0KVqZfpwe6ms4pHuQOJZhsl2Zp8dKdBKxML4fajk5fY/awKeSXObe1l'
    'm3cGpm0yfT0ETbUcyLzt5XsUJa0o80aZQzDnJP9VCfHd+5quPUxMXtl5mTjLqCag/mcFBfek6L6+xbfzL5ZhT'
    '/VECFChLia+AGEkoyf'
)
