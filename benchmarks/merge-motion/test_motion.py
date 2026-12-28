"""Check the packaged merge branch, including a short-lived JPEG crossing."""
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

import agent


def jpeg(image):
    buf = BytesIO()
    image.save(buf, "JPEG", quality=98, subsampling=0)
    return buf.getvalue()


def receipt(frame, tool):
    return SimpleNamespace(frame=frame, info={"grid_frames": 4, "fps": 20},
                           last_action=dict(tool=tool, ok=True, frame=frame))


class MotionChecks(unittest.TestCase):
    board = (1,) + (0,) * 15
    geometry = (54, 54, 96, 96, 78)

    def setUp(self):
        self.base = Image.new("RGB", (416, 416), (42, 42, 42))
        # Show the empty slots too, so the outside of the grid is measurable.
        draw = ImageDraw.Draw(self.base)
        for cell in range(16):
            x = 15 + cell % 4 * 96
            y = 15 + cell // 4 * 96
            shade = 212 if cell == 0 else 164
            draw.rectangle((x, y, x + 78, y + 78), fill=(shade,) * 3)
        self.motion = agent.SlideInMotion.watch(self.base, self.geometry, self.board, 0, receipt(4, "skip"))
        moved = self.base.copy()
        ImageDraw.Draw(moved).rectangle((90, 15, 130, 93), fill=(212, 212, 212))
        self.obs = receipt(12, "skip")
        self.obs.image = jpeg(self.base)
        self.obs.frames = [(f/20, jpeg(moved) if f == 10 else self.obs.image) for f in range(9, 13)]

    def test_motion_and_visibility(self):
        self.assertFalse(self.motion.crossed(self.base))
        self.assertTrue(self.motion.witnessed(self.base, self.obs))
        changed = self.base.copy()
        changed.putpixel(self.motion.anchors[0][0], (228, 228, 228))
        self.assertFalse(self.motion.witnessed(changed, self.obs))
        for offset, data in ((.1, self.obs.frames[1][1]), (.55, self.obs.frames[1][1]), (.5, b"corrupt")):
            self.obs.frames[1] = (offset, data)
            self.assertFalse(self.motion.witnessed(self.base, self.obs))
        self.obs.frames = []
        self.assertFalse(self.motion.witnessed(self.base, self.obs))

    def test_board_gap_only_for_an_actual_merge(self):
        image = self.base.copy()
        ImageDraw.Draw(image).rectangle((111, 15, 189, 93), fill=(212, 212, 212))
        for rank, eligible in ((1, True), (2, False)):
            motion = agent.SlideInMotion.watch(image, self.geometry, (1, rank)+(0,)*14, 2, receipt(4, "skip"))
            self.assertEqual(bool(motion), eligible)
            if motion:
                self.assertFalse(motion.crossed(image))
                for p, color in motion.crossings[0]:
                    image.putpixel(p, color)
                self.assertTrue(motion.crossed(image))

    def test_horizon_is_measured_in_game_frames(self):
        planner = agent.SlidingPuzzle(agent.ARROWS)
        obs = receipt(100, "skip")
        with patch.object(planner, "observed_board", return_value=None) as read:
            for remaining in (0., .19, .2):
                obs.info["remaining_s"] = remaining
                self.assertEqual(planner.decide(self.base, 5., obs), ("skip", {}))
            read.assert_not_called()
            for remaining in (.25, None):
                obs.info["remaining_s"] = remaining
                planner.decide(self.base, 5., obs)
            self.assertEqual(read.call_count, 2)

    def test_no_vote_for_a_blocked_direction(self):
        with patch.object(agent, "merge_direction", side_effect=[0]*30):
            self.assertIsNone(agent.majority_merge_turn(self.board, 0))
        with patch.object(agent, "merge_direction", side_effect=[1]*14 + [2]*14 + [None, 1]):
            self.assertIsNone(agent.majority_merge_turn(self.board, 0))

    def test_handoff_requires_the_intermediate_board_and_receipt(self):
        for clean in (True, False):
            planner = agent.SlidingPuzzle(agent.ARROWS)
            planner.geometry = self.geometry
            planner.last_press = .2
            planner.motion = self.motion
            self.assertIsNone(planner.early_turn(self.base, self.board, receipt(8, "press_key"), .4))
            with patch.object(agent, "merge_direction", return_value=1):
                self.assertEqual(planner.early_turn(self.base, None, self.obs, .6), 1)
            middle = planner.settling[1][0]
            ack = receipt(16, "press_key")
            ack.last_action["ok"] = clean
            with patch.object(planner, "observed_board", return_value=middle):
                self.assertEqual(planner.decide(self.base, .8, ack), ("skip", {}))
            if clean:
                self.assertIsNone(planner.settling)
                self.assertTrue(planner.motion.acknowledged)
                self.assertEqual(planner.motion.frame, 12)
                self.assertEqual(planner.expected, agent.slide_move(middle, 1)[0])
            else:
                self.assertIsNone(planner.motion)
                self.assertIsNotNone(planner.settling)
                with patch.object(planner, "observed_board", return_value=middle):
                    self.assertEqual(planner.decide(self.base, 1.0, receipt(20, "skip"))[0], "skip")
                    self.assertEqual(planner.decide(self.base, 1.6, receipt(32, "skip"))[0], "press_key")
        fresh = agent.SlidingPuzzle(agent.ARROWS)
        self.assertIsNone(fresh.handoff_frame)
        self.assertIsNone(fresh.motion)
        self.assertIsNone(fresh.settling)


if __name__ == "__main__":
    unittest.main()
