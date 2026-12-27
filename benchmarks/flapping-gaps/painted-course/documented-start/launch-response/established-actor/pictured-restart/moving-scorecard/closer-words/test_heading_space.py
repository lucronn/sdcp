from pathlib import Path
import unittest
from PIL import Image, ImageDraw
from agent import component_boxes
from flap_flight import flight_end_heading, split_heading


class HeadingSpaceTests(unittest.TestCase):
    def test_narrow_word_space_on_the_actual_mac_print(self):
        with Image.open(Path(__file__).parent/"fixtures/narrow-flight-print.png") as text:
            view = Image.new("RGB",(480,360),"#64c4d2")
            view.paste(text,(102,126))
        self.assertIsNotNone(flight_end_heading(view,component_boxes))

    def test_equally_wide_central_gaps_do_not_establish_two_words(self):
        ink = Image.new("L",(90,12))
        draw = ImageDraw.Draw(ink)
        draw.rectangle((0,0,29,11),fill=255)
        draw.rectangle((36,0,50,11),fill=255)
        draw.rectangle((57,0,89,11),fill=255)
        self.assertIsNone(split_heading(ink,(0,0,90,12)))
