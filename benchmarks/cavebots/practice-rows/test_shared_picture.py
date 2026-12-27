"""Regression checks for sharing a current picture across practice observers."""
from io import BytesIO
import unittest
from unittest.mock import patch

from PIL import Image

import agent
from cave_excavation import DigReadback
from cave_practice import BuildReadback


def picture(target_y):
    screen = Image.new("RGB", (1600, 900), "cyan")
    screen.paste(agent.CAVE_ROCKS["robot"], (475, target_y - 25, 525, target_y + 25))
    stream = BytesIO()
    screen.save(stream, "JPEG")
    return stream.getvalue()


class SharedPictureTests(unittest.TestCase):
    def test_prior_target_and_new_click_share_current_picture(self):
        first, second = picture(527), picture(420)
        start = dict(image=first, frame=20, elapsed_s=1., grid_frames=4)
        receipt = dict(frame=24, ok=True, tool="click", run_frame=21, received_frame=21)
        next_turn = dict(image=second, frame=24, elapsed_s=1.2, grid_frames=4, fps=20,
                         frames=[(1.15, second), (1.2, second)], last_action=receipt)
        builds, digs = BuildReadback(), DigReadback()
        with patch("cave_excavation.cave_number", side_effect=[10, 11, 11]):
            builds.read_turn(start, dict(tool="click", params=dict(x=500, y=527)), digs)
            with (patch("cave_practice.cave_image", wraps=agent.cave_image) as read,
                  patch("cave_excavation.cave_image", side_effect=AssertionError("extra decode"))):
                _, _, events = builds.read_turn(next_turn, dict(tool="click", params=dict(x=500, y=420)), digs)
        read.assert_called_once()
        self.assertEqual(read.call_args.kwargs["requested"], ((310, 323), (246, 259)))
        self.assertEqual(events["dig_outcome"]["outcome"], "excavated")
        self.assertEqual(events["dig_outcome"]["point"], (300, 316))
        self.assertEqual(events["dig_click"], dict(point=(300, 252), stone=11, kind="robot"))

    def test_disabled_and_full_size_fallback(self):
        packet = dict(image=picture(527), frame=20, elapsed_s=1., grid_frames=4)
        reply = dict(tool="click", params=dict(x=500, y=527))
        builds = BuildReadback()
        with patch("jpeg_rows._decoder", return_value=None):
            with patch("cave_practice.cave_image", wraps=agent.cave_image) as read:
                self.assertEqual(builds.read_turn(packet, reply, None), ("battle", {}, {}))
                self.assertEqual(read.call_args.kwargs["requested"], agent.CAVE_MENU_ROWS)
            with patch("cave_excavation.cave_number", return_value=7):
                _, _, events = builds.read_turn(packet, reply, DigReadback())
        self.assertEqual(events["dig_click"], dict(point=(300, 316), stone=7, kind="robot"))
        self.assertEqual(builds.image_reads["full_only"], 2)
