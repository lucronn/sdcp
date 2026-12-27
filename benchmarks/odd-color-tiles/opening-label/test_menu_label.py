"""An entry must be a single filled control whose complete text supports playing."""
import unittest

from PIL import Image,ImageDraw,ImageFont
from menu_label import start_button


def menu(labels):
    im=Image.new("RGB",(620,410),(18,21,29))
    draw=ImageDraw.Draw(im)
    font=ImageFont.load_default(size=20)
    for i,word in enumerate(labels):
        top=80+76*i
        draw.rounded_rectangle((137,top,484,top+46),radius=18,fill=(214,218,236))
        draw.text((310,top+23),word,fill=(12,13,19),font=font,anchor="mm")
    return im


class VisibleMenuTest(unittest.TestCase):
    def test_single_complete_action(self):
        for word in ("Play","Start","Play today's puzzle"):
            with self.subTest(word=word):
                point=start_button(menu([word]))
                self.assertIsNotNone(point)
                self.assertLess(abs(point[0]-.5),.025)
                self.assertLess(abs(point[1]-.25),.03)

    def test_other_instruction_or_ambiguous_controls(self):
        for labels in ([],[""],["Stop"],["Pay"],["Replay"],["Display"],["Don't play"],["Play trailer"],
                       ["Skip today's puzzle"],["Pay today's puzzle"],["Pray today's puzzle"],["Stay today's puzzle"],["Play","Start"],["Play","Play"]):
            with self.subTest(labels=labels):
                self.assertIsNone(start_button(menu(labels)))
