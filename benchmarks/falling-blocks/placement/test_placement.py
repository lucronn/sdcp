"""Focused replay and geometry checks for the contestant's pictured falling pieces."""

from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "growing-trail"))
from falling_blocks import BlockPlayer, block_keys, placement
from measure_trail import contents


class Placement(unittest.TestCase):
    def test_observed_opening_and_an_unreadable_picture(self):
        rules = json.loads((HERE / "protocol.json").read_bytes())["settings"]
        keys = block_keys(
            rules["original"]["info"]["controls"],
            rules["original"]["info"]["description"],
        )
        self.assertEqual(
            keys,
            block_keys(
                rules["fresh"]["info"]["controls"],
                rules["fresh"]["info"]["description"],
            ),
        )
        self.assertIsNone(
            block_keys("Steer with arrows", "Grow the trail and eat food.")
        )
        files = contents(HERE.parent / "baseline.tar.xz")
        player = BlockPlayer(keys)
        commands = []
        for packet in json.loads(files["pictures.json"])[:60]:
            obs = SimpleNamespace(
                image=files["pictures/" + packet["image"] + ".jpg"],
                last_action={},
                elapsed_s=packet["seconds"],
            )
            commands.append(player.decide(obs))
        self.assertEqual((len(player.grid.xs), len(player.grid.ys)), (10, 20))
        self.assertTrue(any(tool == "press_key" for tool, _ in commands))
        jpg = BytesIO()
        Image.new("RGB", (320, 480)).save(jpg, "JPEG")
        self.assertEqual(
            player.decide(
                SimpleNamespace(image=jpg.getvalue(), elapsed_s=13, last_action={})
            ),
            ("skip", {}),
        )

    def test_vertical_piece_completes_a_four_row_gap(self):
        pile = {(x, y) for x in range(9) for y in range(16, 20)}
        piece = {(x, 3) for x in range(3, 7)}
        self.assertEqual(placement(piece, pile, 10, 20), (1, 9))

    def test_flat_piece_stays_flat_on_an_empty_floor(self):
        piece = {(x, 3) for x in range(3, 7)}
        turns, target = placement(piece, set(), 10, 20)
        self.assertEqual(turns, 0)
        self.assertIn(target, (0, 6))
