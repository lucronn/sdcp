import unittest
from PIL import Image, ImageDraw, ImageOps
from agent import documented_start, pictured_play_symbol


class PicturedPlayTest(unittest.TestCase):
    def picture(self, centers=((128,90),)):
        image = Image.new('RGB',(256,192),'#eaeded')
        d = ImageDraw.Draw(image)
        for x,y in centers:
            d.rounded_rectangle((x-32,y-24,x+32,y+24),radius=7,fill='#283c51')
            d.polygon([(x-9,y-13),(x+12,y),(x-9,y+13)],fill='#f1f4f5')
        return image

    def test_click_lies_in_the_observed_shape(self):
        for x,y in ((128,90),(91,75),(167,120)):
            image = self.picture(((x,y),))
            u,v = pictured_play_symbol(image)
            self.assertGreater(min(image.getpixel((round(256*u),round(192*v)))),200)
            self.assertLess(abs(x-256*u),5)

    def test_two_triangles_or_mirrored_triangle_do_not_select(self):
        self.assertIsNone(pictured_play_symbol(self.picture(((87,90),(164,90)))))
        self.assertIsNone(pictured_play_symbol(ImageOps.mirror(self.picture())))

    def test_rectangle_and_unenclosed_triangle_do_not_select(self):
        empty = self.picture(())
        d = ImageDraw.Draw(empty)
        d.polygon([(100,70),(125,85),(100,100)],fill='white')
        self.assertIsNone(pictured_play_symbol(empty))
        d.rectangle((75,65,160,113),fill='black')
        d.rectangle((104,81,130,101),fill='white')
        self.assertIsNone(pictured_play_symbol(empty))

    def test_requires_a_complete_click_to_start_instruction(self):
        for text in ('Click or tap to start.', 'Tap to begin the round.', 'Turn left. Click to play.'):
            self.assertEqual(documented_start(text), ('click',None))
        for text in ('Rotate with the arrows.', 'Do not click to start.', 'Click to start a timer.'):
            self.assertIsNone(documented_start(text))
        self.assertEqual(documented_start('Click Play to start.'), ('click','play'))
