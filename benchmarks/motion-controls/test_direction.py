"""Exercise paired movement directions and the stationary ball on a paddle."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


HORIZONTAL = ("ArrowLeft", "ArrowRight")
VERTICAL = ("ArrowUp", "ArrowDown")


def opening(controls, balls=(135,)):
    image = Image.new("RGB", (400, 250), "#181b32")
    draw = ImageDraw.Draw(image)
    draw.rectangle((125, 220, 219, 227), fill="#54eecf")
    for x in balls:
        draw.ellipse((x - 6, 206, x + 6, 218), fill="#ffbe38")
        # A dimmer row connects both objects in the first brightness mask.
        draw.rectangle((x - 3, 219, x + 3, 219), fill="#bace76")
    data = BytesIO()
    image.save(data, format="JPEG", quality=98, subsampling=0)
    jpeg = data.getvalue()
    info = dict(width=400, height=250, fps=20, grid_frames=4,
                controls=controls, description="Catch the ball with the bottom paddle.")
    return Observation(frame=4, elapsed_s=.2, frames=[(i / 20, jpeg) for i in range(1, 5)],
                       image=jpeg, held={}, info=info, last_action={}, program=[], program_left_s=0)


class DirectionTests(unittest.TestCase):
    def test_travel_is_not_a_side(self):
        for controls in ("Press Left or Right Arrow to serve. Hold to move the paddle left or right.",
                         "ArrowLeft or ArrowRight to move the paddle left or right. First press serves.",
                         "Slide your paddle right and left using the arrows. Move to serve.",
                         "Arrow keys: left/right. Your first arrow press launches the ball."):
            with self.subTest(controls=controls):
                goal = "Return the ball using the top paddle."
                self.assertEqual(paddle_controls(controls, goal), ("top", HORIZONTAL))
                self.assertTrue(movement_serves(controls, goal))

    def test_vertical_motion_and_reordered_instructions(self):
        controls = "Use Down Arrow or Up Arrow to slide your paddle up and down."
        goal = "Defend the right edge. Catch the ball. The first movement serves."
        for fields in ((controls, goal), (goal, controls)):
            self.assertEqual(paddle_controls(*fields), ("right", VERTICAL))
            self.assertTrue(movement_serves(*fields))

    def test_incompatible_or_prohibited_directions(self):
        goal = "Return the ball on the bottom paddle."
        for controls in ("Hold ArrowLeft or ArrowRight to move the paddle up or down.",
                         "Left Arrow moves your paddle right. Right Arrow moves your paddle left.",
                         "Press left or right arrow. Never slide left or right.",
                         "ArrowLeft / ArrowRight. Use ArrowDown to serve.",
                         "Move the left or right paddle using ArrowLeft and ArrowRight.",
                         "Use the arrow keys to move the paddle left and up."):
            with self.subTest(controls=controls):
                self.assertIsNone(paddle_controls(controls, goal))
        self.assertIsNone(paddle_controls("Hold ↑ or ↓.", "Catch the ball on the right or left paddle."))

    def test_launch_needs_an_explicit_link(self):
        for goal in ("Move after the serve.", "Press Enter to serve.", "Move to serve. Wait to serve.",
                     "Use the left arrow to serve."):
            self.assertFalse(movement_serves("Hold ← or → to slide.", goal))

    def test_resting_ball_separates_from_guard(self):
        controls = "Press either left or right arrow to serve. Hold to move the paddle left or right."
        for centers, expected in (((135,), "ArrowLeft"), ((209,), "ArrowRight"), ((), None),
                                  ((135, 209), None)):
            with self.subTest(centers=centers):
                obs = opening(controls, centers)
                action = Agent().step(obs, tools(400, 250))
                validate(action.tool, action.params, 400, 250)
                if expected:
                    self.assertEqual(action.tool, "hold_keys")
                    self.assertEqual(action.params["keys"], [expected])
                    self.assertIn(action.params["duration_ms"], (50, 100, 150))
                else:
                    self.assertEqual(action.tool, "skip")


if __name__ == "__main__":
    sys.path[:0] = [str(Path(name).resolve()) for name in sys.argv[1:3]]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    from paddle import movement_serves, paddle_controls
    unittest.main(argv=sys.argv[:1], verbosity=2)
