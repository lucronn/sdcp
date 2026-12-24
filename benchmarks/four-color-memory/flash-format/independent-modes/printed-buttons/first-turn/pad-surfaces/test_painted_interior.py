from unittest import TestCase, mock
from PIL import Image, ImageDraw

from agent import component_boxes
from flash_sequence import MenuGrowingPattern, painted_interior
from test_menu_pattern import picture


class PaintedInteriorTests(TestCase):
    def test_only_the_center_connected_area_can_explain_the_box(self):
        mask = Image.new("L",(20,20),0)
        draw = ImageDraw.Draw(mask)
        draw.rectangle((0,0,19,19),outline=255)
        draw.rectangle((2,2,17,17),fill=255)
        self.assertFalse(painted_interior(mask,(0,0,20,20)))
        draw.line((9,0,9,2),fill=255)
        self.assertTrue(painted_interior(mask,(0,0,20,20)))
        mask.putpixel((9,9),0)
        self.assertFalse(painted_interior(mask,(0,0,20,20)))

    def test_sparse_marks_and_fifth_painted_control(self):
        mask = Image.new("L",(100,80))
        draw = ImageDraw.Draw(mask)
        for x,y in ((26,20),(56,20),(26,48),(56,48)):
            draw.rectangle((x,y,x+15,y+15),fill=255)
        draw.line((2,12,17,27),fill=255,width=2)
        game = MenuGrowingPattern(component_boxes,None)
        def centers():
            return game.pad_centers(mask,require_complete=True,require_painted=True)
        self.assertEqual(len(centers()),4)
        draw.rectangle((2,12,17,27),fill=255)
        self.assertEqual(centers(),())

    def test_failed_picture_is_reused_but_next_picture_can_qualify(self):
        game = MenuGrowingPattern(component_boxes,None)
        clipped, complete = picture(-95), picture()
        with mock.patch.object(game,"locate",wraps=game.locate) as locate:
            self.assertIsNone(game.sample(clipped))
            self.assertIsNone(game.sample(memoryview(clipped).tobytes()))
            self.assertEqual(locate.call_count,1)
            self.assertEqual(len(game.sample(complete)),4)
            self.assertEqual(locate.call_count,2)
