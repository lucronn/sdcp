"""Exercise weak color evidence on squares and circles without a game-specific palette."""
from io import BytesIO
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw
from agent import square_faces
from odd_color import OddColor, read_board


CENTERS = ((110,110), (278,110), (110,278), (278,278))
COMMON = (132, 128, 144)


def board(changes, circles=False):
    picture = Image.new("RGB", (388,388), (29,32,28))
    draw = ImageDraw.Draw(picture)
    for i, (x,y) in enumerate(CENTERS):
        color = tuple(a+b for a,b in zip(COMMON, changes.get(i, (0,0,0))))
        bounds = (x-53,y-53,x+53,y+53)
        if circles:
            draw.ellipse(bounds, fill=color)
        else:
            draw.rounded_rectangle(bounds, 4, fill=color)
    return picture


def decide(reader, frame, picture, receipt=None):
    wire = BytesIO()
    picture.save(wire, format="PNG")
    obs = SimpleNamespace(frame=frame, image=wire.getvalue(), last_action=receipt,
                          info={"width":picture.width, "height":picture.height})
    return reader.decide(obs, square_faces)


class FaintColorTest(unittest.TestCase):
    def test_small_signed_differences_and_positions(self):
        for circles in (False, True):
            for pos, delta in enumerate(((0,2,0),(-3,-1,-1),(2,2,2),(0,0,-2))):
                with self.subTest(circles=circles,pos=pos):
                    found = read_board(board({pos:delta}, circles), square_faces)
                    self.assertIsNotNone(found)
                    self.assertEqual(found.index, pos)
                    self.assertTrue(found.faint)

    def test_reject_uncertain_peers_and_single_level(self):
        for changes in ({}, {2:(1,0,0)}, {0:(2,2,2), 2:(2,2,2)},
                        {0:(0,0,1), 3:(3,0,0)}):
            self.assertIsNone(read_board(board(changes), square_faces))

    def test_compression_blocks_and_center_only_changes(self):
        for radius in (4, 9, 18):
            picture = board({})
            draw = ImageDraw.Draw(picture)
            x,y = CENTERS[1]
            draw.rectangle((x-radius,y-radius,x+radius,y+radius), fill=(135,128,144))
            self.assertIsNone(read_board(picture, square_faces))
        # A divergent peripheral sample on an ordinary peer invalidates a weak board.
        picture = board({3:(0,3,0)})
        x,y = CENTERS[0]
        ImageDraw.Draw(picture).rectangle((x+17,y-9,x+34,y+9),fill=(133,128,144))
        self.assertIsNone(read_board(picture, square_faces))

    def test_successive_cameras_must_agree_and_delivery_prevents_double_click(self):
        plus, minus = (board({0:d}) for d in ((2,0,0),(-2,0,0)))
        reader = OddColor()
        self.assertEqual(decide(reader,4,plus)[0], "skip")
        self.assertEqual(decide(reader,8,minus)[0], "skip")
        self.assertEqual(decide(reader,12,minus)[0], "click")
        receipt = {"tool":"click","ok":True,"error":None,"received_frame":13,"run_frame":13,"frame":16}
        self.assertEqual(decide(reader,16,minus,receipt)[0], "skip")
        self.assertEqual(decide(reader,20,minus)[0], "skip")


if __name__=="__main__":
    unittest.main()
