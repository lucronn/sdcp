import unittest
from pathlib import Path

from PIL import Image

from race_score import read_race_score


class LinuxRaceScoreTests(unittest.TestCase):
    def test_two_original_linux_scores_and_a_damaged_digit(self):
        fixture = Path(__file__).parent / "fixtures" / "linux-racing-hud.png"
        with Image.open(fixture) as sheet:
            for row, points in enumerate((56, 169)):
                board = Image.new("RGB", (256, 256), (254, 222, 173))
                board.paste(sheet.crop((0, row * 16, 54, (row + 1) * 16)), (10, 8))
                self.assertEqual(read_race_score(board), ("racing", points))
        # Leave visible ink in the final slot but remove most of its strokes.
        board.paste((254, 222, 173), (28, 13, 37, 24))
        self.assertEqual(read_race_score(board), ("racing", None))
