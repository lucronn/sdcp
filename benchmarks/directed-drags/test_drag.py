"""Exercise the extracted player and organizer protocol on uncertain drops."""
from io import BytesIO
import unittest

from PIL import Image, ImageDraw

import agent
from gga.protocol import Observation, tools, validate


SIZE = 440, 260
GOAL = "Drag the green parcel onto the purple tray."


def picture(items=((80, 70),), target=True):
    board = Image.new("RGB", SIZE, "#222222")
    draw = ImageDraw.Draw(board)
    for x, y in items:
        draw.ellipse((x - 15, y - 15, x + 15, y + 15), fill="#25ce53")
    if target:
        draw.rectangle((295, 165, 325, 195), fill="#9f43e5")
    buf = BytesIO()
    board.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def observation(jpeg, goal=GOAL, frame=4, **extra):
    info = dict(width=SIZE[0], height=SIZE[1], description=goal, controls="Left mouse drag",
                grid_frames=4, fps=20)
    return Observation(image=jpeg, info=info, elapsed_s=frame / 20, frame=frame,
                       frames=[((frame - 2) / 20, jpeg), (frame / 20, jpeg)], **extra)


class DropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.player = agent.Agent()
        cls.tools = tools(*SIZE)
        cls.board = picture()

    def reply(self, obs):
        result = self.player.step(obs, self.tools)
        validate(result.tool, result.params, *SIZE)
        return result

    def test_ambiguous_instructions(self):
        for goal in ("Do not drag the green parcel onto the purple tray.",
                     "Move the green parcel away from the purple tray.",
                     "Drag the green parcel onto the green tray.",
                     GOAL + " Or swap them.", "Drag the green parcel.",
                     GOAL + " Avoid the red pad.", GOAL + " Use the right button.",
                     GOAL + " Then drag the purple tray onto the green parcel."):
            with self.subTest(goal=goal):
                self.assertEqual(self.reply(observation(self.board, goal)).tool, "skip")

    def test_unreliable_images(self):
        for jpeg in (picture(()), picture(((80, 70), (190, 95))), picture(target=False),
                     b"corrupt", b""):
            self.assertEqual(self.reply(observation(jpeg)).tool, "skip")
        for earlier in ([(0, self.board)], [(.15, picture(((130, 75),)))], [(.2, self.board)]):
            obs = observation(self.board)
            obs.frames = earlier
            self.assertEqual(self.reply(obs).tool, "skip")
        for invalid in (dict(width=0), dict(height=250), dict(grid_frames=0), dict(max_steps=2)):
            obs = observation(self.board)
            obs.info.update(invalid)
            self.assertEqual(self.reply(obs).tool, "skip")

    def test_held_or_pending(self):
        for state in (dict(held={"buttons": ["left"]}), dict(program_left_s=.3),
                      dict(program=[{"buttons": ["left"], "start_frame": 6, "end_frame": 8}])):
            self.assertEqual(self.reply(observation(self.board, **state)).tool, "skip")

    def test_same_then_changed_then_reset(self):
        first = self.reply(observation(self.board))
        self.assertEqual(first.tool, "drag")
        for key, center in zip(("x", "y", "x2", "y2"), (80, 70, 310, 180)):
            self.assertAlmostEqual(first.params[key], center, delta=2)
        self.assertEqual(self.reply(observation(self.board, frame=32)).tool, "skip")
        other = picture(((160, 80),))
        neutral = [dict(buttons=[], start_frame=30, end_frame=230)]
        self.assertEqual(self.reply(observation(other, frame=36, program=neutral)).tool, "drag")
        self.assertEqual(self.reply(observation(other, frame=64)).tool, "skip")
        receipt = dict(dropped=[dict(code="reload")])
        self.assertEqual(self.reply(observation(other, frame=68, last_action=receipt)).tool, "drag")
        self.assertEqual(self.reply(observation(other)).tool, "drag")


if __name__ == "__main__":
    unittest.main()
