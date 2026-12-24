from io import BytesIO
import unittest

from PIL import Image, ImageDraw, ImageFont
from agent import pictured_mode_start


def menu(words, *, dark=False, offset=0):
    picture = Image.new("RGB",(880,420),"#5f7686")
    draw = ImageDraw.Draw(picture)
    face,ink = ("#28272f","white") if dark else ("#f5ece0","#201e18")
    font = ImageFont.load_default(size=21)
    centers = [(210+offset,162),(535+offset,223)]
    for word,(x,y) in zip(words,centers):
        draw.rounded_rectangle((x-86,y-22,x+86,y+22),radius=3,fill=face)
        draw.text((x,y),word,font=font,fill=ink,anchor="mm")
    out = BytesIO()
    picture.save(out,format="JPEG",quality=90)
    return out.getvalue(), centers


class PrintedButtonTests(unittest.TestCase):
    def test_arbitrary_words_follow_the_print_across_positions_and_polarities(self):
        for dark,offset,words in ((False,0,("Forest Mode","River Mode")),
                                  (True,47,("River Mode","Forest Mode"))):
            picture,centers = menu(words,dark=dark,offset=offset)
            for i,word in enumerate(words):
                with self.subTest(word=word,dark=dark):
                    point = pictured_mode_start(picture,word.lower())
                    self.assertIsNotNone(point)
                    x,y = centers[i]
                    self.assertAlmostEqual(point[0]*880,x,delta=4)
                    self.assertAlmostEqual(point[1]*420,y,delta=4)

    def test_similar_absent_and_duplicate_names_withhold_the_click(self):
        picture,_ = menu(("Easy Mode","Hard Mode"))
        for word in ("Busy Mode","Had Mode","Herd Mode","East Mode","Easymode"):
            self.assertIsNone(pictured_mode_start(picture,word))
        duplicate,_ = menu(("Forest Mode","Forest Mode"),dark=True)
        self.assertIsNone(pictured_mode_start(duplicate,"Forest Mode"))
