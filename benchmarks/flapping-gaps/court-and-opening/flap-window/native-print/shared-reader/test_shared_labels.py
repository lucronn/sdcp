import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw

import agent


class SharedLabelsTests(unittest.TestCase):
    def test_each_camera_size_is_prepared_once_per_decision(self):
        image=Image.new("RGB",(240,120),"white")
        ImageDraw.Draw(image).text((70,50),"Game Over!",fill="red",font_size=20)
        small=image.resize((190,95))
        reader=agent.shared_game_label_reader()
        checks=((small,"game over!"),(image,"game over!"),(small,"start"),(image,"start"))
        expected=[agent.locate_game_label(im,word) for im,word in checks]
        with patch.object(agent,"game_label_planes",wraps=agent.game_label_planes) as prepare:
            self.assertEqual([reader(im,word) for im,word in checks],expected)
            self.assertEqual(prepare.call_count,2)
            agent.shared_game_label_reader()(small,"start")
            self.assertEqual(prepare.call_count,3)
