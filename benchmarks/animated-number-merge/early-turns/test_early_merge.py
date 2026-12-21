import unittest
from types import SimpleNamespace
from unittest.mock import patch

import agent
from PIL import Image, ImageDraw


class EarlyMergeTests(unittest.TestCase):
    board = (1,) + (0,) * 15
    geometry = (36, 36, 48, 48, 38)

    def image(self):
        image = Image.new("RGB", (220, 220), (40, 40, 40))
        ImageDraw.Draw(image).rectangle((17, 17, 55, 55), fill=(220, 218, 200))
        return image

    def receipt(self, frame, tool, **flags):
        return SimpleNamespace(
            frame=frame,
            info={"grid_frames": 4},
            last_action=dict(frame=frame, tool=tool, ok=True, **flags),
        )

    def motion(self, image):
        return agent.SlideInMotion.watch(
            image, self.geometry, self.board, 0, self.receipt(4, "skip")
        )

    def test_every_spawn_must_agree(self):
        moved, _ = agent.slide_move(self.board, 0)
        children = agent.possible_merge_spawns(moved)
        self.assertEqual(len(set(children)), 30)
        for last, accepted in ((2, True), (0, False), (None, False)):
            with patch(
                "agent.merge_direction", side_effect=[2] * 29 + [last]
            ) as planner:
                turn = agent.unanimous_merge_turn(self.board, 0)
                self.assertEqual(turn, (2, children) if accepted else None)
                self.assertEqual(
                    [call.args[0] for call in planner.call_args_list], list(children)
                )
        self.assertIsNone(agent.unanimous_merge_turn(self.board, 2))

    def test_pixels_must_cross_the_gap_at_both_offsets(self):
        image = self.image()
        motion = self.motion(image)
        self.assertFalse(motion.crossed(image))
        for point, color in motion.crossings[0][:-1]:
            image.putpixel(point, color)
        self.assertFalse(motion.crossed(image))
        point, color = motion.crossings[0][-1]
        image.putpixel(point, color)
        self.assertTrue(motion.crossed(image))
        self.assertFalse(motion.crossed(image.resize((120, 120))))
        image.putpixel(motion.anchors[0][0], (0, 0, 0))
        self.assertFalse(motion.crossed(image))

    def test_acknowledgements_and_fresh_pictures_are_required(self):
        image = self.image()
        for changed in (
            "none",
            "drop",
            "gap",
            "different",
            "replaced",
            "readable",
            "late",
            "no frame",
        ):
            with self.subTest(changed=changed):
                player = agent.SlidingPuzzle(agent.ARROWS)
                player.motion = self.motion(image)
                player.last_press = 1.0
                frame = image.copy()
                for point, color in player.motion.crossings[0]:
                    frame.putpixel(point, color)
                first = self.receipt(8, "press_key", dropped=changed == "drop")
                second = self.receipt(
                    16 if changed == "gap" else 12,
                    "skip",
                    replaced=changed == "replaced",
                )
                if changed == "no frame":
                    del second.frame
                board = None if changed == "different" else self.board
                self.assertIsNone(player.early_turn(image, board, first, 1.2))
                with patch("agent.merge_direction", return_value=1):
                    result = player.early_turn(
                        frame,
                        self.board if changed == "readable" else None,
                        second,
                        1.6 if changed == "late" else 1.4,
                    )
                    self.assertEqual(result, 1 if changed == "none" else None)
                    self.assertIsNone(player.early_turn(frame, None, second, 1.4))

    def test_waits_for_the_second_slide_and_a_new_tile(self):
        player = agent.SlidingPuzzle(agent.ARROWS)
        middle = agent.possible_merge_spawns(agent.slide_move(self.board, 0)[0])
        player.settling = (1.4, middle, 1)
        endpoint = agent.possible_merge_spawns(agent.slide_move(middle[0], 1)[0])[0]
        with (
            patch.object(player, "observed_board", side_effect=[middle[0], endpoint]),
            patch("agent.slide_direction", return_value=0),
        ):
            self.assertEqual(player.decide(self.image(), 1.6)[0], "skip")
            self.assertEqual(player.decide(self.image(), 1.8)[0], "press_key")
            self.assertIsNone(player.settling)
