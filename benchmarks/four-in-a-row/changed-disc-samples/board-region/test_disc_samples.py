import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image

from column_game import ColumnGame, DiscSamples, cell_colors


GRID = (tuple(range(10,80,10)), tuple(range(10,70,10)))


class DiscSampleTests(unittest.TestCase):
    def test_only_the_changed_rgb_patch_is_remeasured_even_if_its_median_is_equal(self):
        source = Image.new("RGB", (90, 80), (124, 38, 50))
        reader = DiscSamples(GRID)
        saved = reader.read(source)
        reference = saved.copy()
        source.putpixel((0,0), (0,0,0))
        with patch("column_game.np.median", wraps=np.median) as reduction:
            self.assertIs(reader.read(source), saved)
            reduction.assert_not_called()
            source.putpixel((10,60), (1,2,3))
            np.testing.assert_array_equal(reader.read(source), reference)
            self.assertEqual(reduction.call_args.args[0].shape, (1,3,3,3))
        source.paste((15,220,8), (9,59,12,62))
        actual = reader.read(source)
        np.testing.assert_array_equal(actual, cell_colors(source, GRID))
        np.testing.assert_array_equal(saved, reference)
        np.testing.assert_array_equal(actual[0], (15,220,8))

    def test_fallback_at_a_clipped_edge_and_a_new_board_do_not_inherit_samples(self):
        source = Image.new("RGB", (90, 80), (124, 38, 50))
        reader = DiscSamples(GRID)
        reader.read(source)
        smaller = source.crop((0,0,71,61))
        with patch("column_game.cell_colors", wraps=cell_colors) as scalar:
            np.testing.assert_array_equal(reader.read(smaller), cell_colors(smaller, GRID))
            scalar.assert_called_once()
        self.assertIsNone(reader.previous)
        source.paste((1,2,3), (0,0,90,80))
        np.testing.assert_array_equal(reader.read(source), cell_colors(source,GRID))
        new_reader = DiscSamples(GRID)
        self.assertIsNone(new_reader.previous)
        np.testing.assert_array_equal(new_reader.read(smaller), cell_colors(smaller, GRID))

    def test_identical_camera_rechecks_the_pending_drop_and_mutable_input_is_reread(self):
        source = Image.new("RGB", (90,80), "white")
        player = ColumnGame()
        obs = SimpleNamespace(image=b"camera",elapsed_s=.2,info={"width":900,"height":800})
        with patch("column_game.board_grid", return_value=GRID), patch("column_game.choose_column", return_value=3):
            calls = []
            def thumbnail(camera, width):
                calls.append(camera)
                return source
            tool, target = player.decide(obs,thumbnail,None)
            self.assertEqual((tool,target),("click",{"x":400,"y":600}))
            self.assertEqual(player.decide(obs,thumbnail,None),("skip",{}))
            self.assertEqual(len(calls),1)
            obs.image = bytearray(b"changing")
            self.assertEqual(player.decide(obs,thumbnail,None),("skip",{}))
            source.paste((0,0,0),(39,59,42,62))
            source.paste((200,10,10),(19,59,22,62))
            self.assertEqual(player.decide(obs,thumbnail,None)[0],"click")
            self.assertEqual(len(calls),3)

    def test_supplied_rectangle_matches_global_sample_coordinates(self):
        image = Image.fromarray(np.random.default_rng(19).integers(0, 256, (80,90,3),dtype=np.uint8))
        reader = DiscSamples(GRID)
        actual = reader.read_camera(b"frame", image.size, lambda *_: self.fail("unneeded full read"),
                                    lambda _, size, box: image.crop(box))
        self.assertEqual(actual,image.size)
        np.testing.assert_array_equal(reader.colors,cell_colors(image,GRID))

    def test_unavailable_or_wrong_sized_region_falls_back_to_the_current_full_camera(self):
        for unavailable in (None,Image.new("RGB",(1,1))):
            reader = DiscSamples(GRID)
            image = Image.new("RGB",(115,90),(15,30,45))
            size = reader.read_camera(b"new", (90,80), lambda *_: image,
                                      lambda *_: unavailable)
            self.assertEqual(size,image.size)
            np.testing.assert_array_equal(reader.colors,cell_colors(image,GRID))
