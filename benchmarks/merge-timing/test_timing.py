"""Exercise motion checks with the generated player imported as agent."""
from unittest import TestCase, main
from unittest.mock import patch

from PIL import Image, ImageDraw

import agent
import test_motion


class GridTiming(TestCase):
    def setUp(self):
        example = test_motion.MotionChecks()
        example.setUp()
        self.obs = example.obs
        self.image = example.base
        self.geometry = example.geometry
        self.player = agent.SlidingPuzzle(agent.ARROWS)
        self.player.confirmed_geometry = self.player.geometry = self.geometry
        self.player.motion = example.motion
        self.player.motion.acknowledged = True
        self.player.last_press = .2
        self.player.last_board = example.board
        self.player.expected = agent.slide_move(example.board, 0)[0]
        draw = ImageDraw.Draw(self.image)
        for index in range(1, 16):
            x = 15 + index % 4 * 96
            y = 15 + index // 4 * 96
            draw.rectangle((x, y, x + 78, y + 78), fill=(164, 164, 164))
        self.obs.image = test_motion.jpeg(self.image)
        self.obs.frames[-1] = (.6, self.obs.image)

    def test_clipped_gutters(self):
        self.assertTrue(agent.slide_edges_visible(self.image, self.geometry))
        for x, y in ((47, 54), (54, 47), (80, 54), (54, 80)):
            self.assertFalse(agent.slide_edges_visible(self.image, (x, y, 96, 96, 78)))

    def test_shift_with_identical_corners(self):
        # A moving grid can look like a tile crossing a gap.
        from test_sliding_tiles import picture
        from merge_board import _engine

        def board(y):
            frame = picture([0, 0, 2, 2] + [0] * 12, origin=(60, y))
            draw = ImageDraw.Draw(frame)
            for index in range(4, 16):
                left = 60 + index % 4 * 70
                top = y + index // 4 * 70
                draw.rounded_rectangle((left, top, left + 63, top + 63), radius=3, fill="#d4c7ab")
            background = Image.new("RGB", frame.size, "#34435c")
            background.paste(frame.crop((60, y, 334, y + 274)), (60, y))
            return background

        self.assertIsNotNone(_engine())
        player = agent.SlidingPuzzle(agent.ARROWS)
        original, shifted = board(60), board(80)
        self.assertEqual(player.decide(original, 1., test_motion.receipt(4, "skip")),
                         ("press_key", {"key": agent.ARROWS[1]}))
        player.decide(original, 1.2, test_motion.receipt(8, "press_key"))
        self.assertTrue(player.motion.crossed(shifted))
        self.assertIsNone(agent.sliding_board(shifted, player.geometry))
        self.assertEqual(player.decide(shifted, 1.4, test_motion.receipt(12, "skip")), ("skip", {}))
        self.assertIsNone(player.settling)

    def test_unreadable_but_moving(self):
        votes = [0] * 12 + [1] * 18
        with patch.object(agent, "sliding_board", return_value=None), \
                patch.object(agent, "sliding_geometry") as find, \
                patch.object(agent, "merge_direction", side_effect=votes) as choose:
            reply = self.player.decide(self.image, .6, self.obs)
        self.assertEqual(reply, ("press_key", {"key": agent.ARROWS[1]}))
        self.assertEqual(choose.call_count, 30)
        self.assertEqual(len(set(call.args[0] for call in choose.call_args_list)), 30)
        find.assert_not_called()
        self.assertIsNone(self.player.motion)
        self.assertEqual(self.player.handoff_frame, 16)
        self.assertEqual(self.player.geometry, self.geometry)
        middle = self.player.settling[1][0]
        with patch.object(agent, "sliding_board", return_value=middle):
            ack = test_motion.receipt(16, "press_key")
            self.assertEqual(self.player.decide(self.image, .8, ack), ("skip", {}))
        self.assertIsNone(self.player.settling)
        self.assertEqual(self.player.expected, agent.slide_move(middle, 1)[0])

    def wait_for_recovery(self):
        with patch.object(agent, "sliding_board", return_value=None), \
                patch.object(agent, "sliding_geometry", return_value=None) as find, \
                patch.object(agent, "merge_direction") as choose:
            self.assertEqual(self.player.decide(self.image, .6, self.obs), ("skip", {}))
        find.assert_called_once()
        choose.assert_not_called()
        self.assertIsNone(self.player.motion)
        self.assertIsNone(self.player.settling)

    def test_corner_changed(self):
        self.image.putpixel(self.player.motion.anchors[0][0], (233, 233, 233))
        self.wait_for_recovery()

    def test_missing_intermediate_pictures(self):
        self.obs.frames = []
        self.wait_for_recovery()

    def test_gap(self):
        self.obs.frame += 4
        self.obs.last_action["frame"] += 4
        self.wait_for_recovery()

    def test_replaced_receipt(self):
        self.obs.last_action["replaced"] = True
        self.wait_for_recovery()

    def test_no_acknowledgement(self):
        self.player.motion.acknowledged = False
        self.wait_for_recovery()

    def test_missing_receipt(self):
        self.obs.last_action = None
        self.wait_for_recovery()

    def test_pending_recovery(self):
        self.player.pending_recovery = (self.player.last_board, .4)
        with patch.object(agent, "sliding_board", return_value=None), \
                patch.object(agent, "sliding_geometry", return_value=None) as find, \
                patch.object(agent, "merge_direction", return_value=None):
            self.assertEqual(self.player.decide(self.image, .6, self.obs), ("skip", {}))
        find.assert_called_once()


if __name__ == "__main__":
    main()
