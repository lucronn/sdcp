"""Regression tests for single-outlier boards and camera/receipt sequencing."""
from io import BytesIO
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw

from agent import square_faces
from odd_color import OddColor, read_board, shade_task


def board(colored, n=3, circles=False, decoration=False):
    image = Image.new("RGB", (260,200), (31,32,30))
    draw = ImageDraw.Draw(image)
    for j in range(n):
        for i in range(n):
            x,y = 44+i*51,24+j*51
            color = colored.get(j*n+i, (148,168,130))
            shape = (x,y,x+43,y+43)
            if circles:
                draw.ellipse(shape,fill=color)
            else:
                draw.rounded_rectangle(shape,4,fill=color)
    if decoration:
        draw.line((4,10,180,10),fill=(255,255,255),width=2)
    return image


def photograph(image):
    buf = BytesIO()
    image.save(buf,format="JPEG",quality=88)
    return buf.getvalue()


class OddColorTest(unittest.TestCase):
    def test_rules_require_single_different_color_and_click(self):
        self.assertTrue(shade_task("click to select","choose the one circle whose color differs from the rest."))
        self.assertFalse(shade_task("click a tile","connect tiles of the same color"))
        self.assertFalse(shade_task("press left or right","choose the one square whose shade differs"))

    def test_one_small_difference_and_negative_boards(self):
        for circle in (False,True):
            result = read_board(board({3:(148,174,130)},circles=circle),square_faces)
            self.assertEqual(result.index,3)
        for palette in ({},{2:(175,193,150),5:(171,189,146)}):
            self.assertIsNone(read_board(board(palette),square_faces))

    def test_acknowledgment_and_fresh_visible_board(self):
        reader = OddColor()
        first = board({2:(138,183,119)})
        def decide(frame,image,receipt=None):
            return reader.decide(SimpleNamespace(frame=frame,image=photograph(image),last_action=receipt,
                                 info={"width":260,"height":200}),square_faces)
        self.assertEqual(decide(4,first)[0],"skip")
        self.assertEqual(decide(8,first)[0],"click")
        refused = {"tool":"click","ok":False,"frame":12,"error":"refused"}
        self.assertEqual(decide(12,first,refused)[0],"skip")
        self.assertEqual(decide(16,first)[0],"skip")
        self.assertEqual(decide(20,first)[0],"click")
        receipt = {"tool":"click","ok":True,"frame":24,"error":None,"run_frame":21,"received_frame":21}
        self.assertEqual(decide(24,board({2:(138,183,119)},decoration=True),receipt)[0],"skip")
        self.assertEqual(decide(28,first)[0],"skip")
        new = board({6:(173,184,130)})
        self.assertEqual(decide(32,new)[0],"skip")
        action, point = decide(36,new)
        self.assertEqual(action,"click")
        self.assertLess(abs(point["x"]-66)+abs(point["y"]-148),5)
