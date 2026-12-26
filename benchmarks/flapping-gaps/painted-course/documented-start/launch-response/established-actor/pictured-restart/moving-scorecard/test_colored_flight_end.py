from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from PIL import Image
from agent import component_boxes
from flap_flight import FlapFlight, flight_end_heading


class FlightEndPrintTests(TestCase):
    def setUp(self):
        with Image.open(Path(__file__).parent / "fixtures/colored-score-heading.png") as im:
            self.printed = im.convert("RGB")

    def screen(self, parts):
        image = Image.new("RGB",(480,360),"#68c1cf")
        for panel, pos in parts:
            image.paste(panel,pos)
        return image

    def test_both_words_read_at_a_different_position(self):
        raw = self.screen([(self.printed,(126,100))])
        box = flight_end_heading(raw,component_boxes)
        self.assertIsNotNone(box)
        self.assertTrue(125 <= box[0] < 150 and box[1] >= 100)

    def test_a_single_word_reversed_words_or_duplicate_headings_do_not_match(self):
        game = self.printed.crop((0,0,76,self.printed.height))
        over = self.printed.crop((76,0,self.printed.width,self.printed.height))
        for parts in ([(game,(126,100))],
                      [(over,(126,100)),(game,(196,100))],
                      [(self.printed,(126,80)),(self.printed,(126,190))]):
            with self.subTest(parts=len(parts)):
                self.assertIsNone(flight_end_heading(self.screen(parts),component_boxes))

    def test_need_two_pictures_at_one_position_and_one_retry_per_panel(self):
        player = FlapFlight("Space","press space to restart after game over.",("Space",True))
        player.title = SimpleNamespace(ink=True,features=True)
        obs = SimpleNamespace(image=b"current",frames=[(.35,b"previous")])
        view = lambda raw, width: raw
        with patch("flap_flight.flight_end_heading",side_effect=[(4,5,65,14),None]):
            self.assertFalse(player.scorecard_visible(obs,8,4,20,None,view,component_boxes))
        obs.frames = [(1.15,b"previous")]
        with patch("flap_flight.flight_end_heading",return_value=(4,5,65,14)):
            self.assertTrue(player.scorecard_visible(obs,24,4,20,None,view,component_boxes))
            self.assertFalse(player.scorecard_visible(obs,40,4,20,None,view,component_boxes))
