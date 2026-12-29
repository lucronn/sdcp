"""Check motion grounding with ordinary key names and decorated camera views."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


GOAL = "Return the ball with your paddle."


def packet(controls, *, direction="bottom", stationary=False, balls=(129,), guards=(220,)):
    frames = []
    for tick in range(1, 5):
        image = Image.new("RGB", (400, 250), "#122338")
        draw = ImageDraw.Draw(image)
        # The edge of a banner is longer and thinner than the paddle. The
        # hollow mark inside it has a bounding box the size of a real ball.
        draw.rectangle((140, 204, 259, 205), fill="#5eeadd")
        draw.rectangle((188, 169, 202, 183), outline="white", width=3)
        for y in guards:
            draw.rectangle((163, y, 236, y + 8), fill="#5eeadd")
        for x in balls:
            y = 82 if stationary else 82 + 5 * tick
            draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill="#ffbc55")
        if direction == "top":
            image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        if direction == "left":
            image = image.transpose(Image.Transpose.ROTATE_270)
        if direction == "right":
            image = image.transpose(Image.Transpose.TRANSPOSE)
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=95, subsampling=0)
        frames.append((tick / 20, buffer.getvalue()))
    info = dict(width=image.width, height=image.height, controls=controls, description=GOAL,
                fps=20, grid_frames=4)
    return Observation(frame=4, elapsed_s=.2, info=info, image=frames[-1][1],
                       frames=frames, held={}, last_action={}, program=[], program_left_s=0)


def play(obs):
    size = obs.info["width"], obs.info["height"]
    action = Agent().step(obs, tools(*size))
    validate(action.tool, action.params, *size)
    return action.tool, action.params


class CourtGrounding(unittest.TestCase):
    def test_implicit_keys_require_a_gesture(self):
        for sentence, keys in (("Hold Left or Right to move.", ("ArrowLeft", "ArrowRight")),
                               ("Slide your paddle with Down / Up.", ("ArrowUp", "ArrowDown")),
                               ("Use Up and Down arrows to move.", ("ArrowUp", "ArrowDown"))):
            for pair in ((sentence, GOAL), (GOAL, sentence)):
                with self.subTest(pair=pair):
                    self.assertEqual(paddle_controls(*pair), (None, keys))
        self.assertIsNone(paddle_controls("The ball goes left or right.", GOAL))

    def test_conflicting_axes_and_restrictions(self):
        for text in ("Hold Left or Right to move up.", "Press Up or Left to move.",
                     "Hold Left or Right to move. Use W/S to move.",
                     "Hold Left or Right to move the ball.",
                     "Hold Left or Right to move. Up and Down to control the paddle.",
                     "Hold Up and Down to move. Press Up to move down.",
                     "Use Left and Right to move. The paddle moves in reverse.",
                     "Never hold Left or Right to move.", "Hold Up / Down to move the camera.",
                     "Hold Left or Right to move only if the light turns on.",
                     "Hold Left or Right to move. Hold Up or Down to steer."):
            with self.subTest(text=text):
                self.assertIsNone(paddle_controls(text, GOAL))

    def test_axis_and_observed_edge_agree(self):
        for edge in ("top", "bottom", "left", "right"):
            vertical = edge in ("left", "right")
            controls = "Hold Up or Down to move." if vertical else "Hold Left or Right to move."
            for x in (129, 272):
                with self.subTest(edge=edge, x=x):
                    tool, params = play(packet(controls, direction=edge, balls=(x,)))
                    self.assertEqual(tool, "hold_keys")
                    keys = ("ArrowUp", "ArrowDown") if vertical else ("ArrowLeft", "ArrowRight")
                    self.assertEqual(params["keys"], [keys[x > 200]])
                    self.assertIn(params["duration_ms"], (50, 100, 150))

    def test_serve_requires_a_single_filled_ball_and_a_control_link(self):
        controls = "Hold Up or Down to move."
        self.assertEqual(play(packet(controls, direction="left", stationary=True)), ("skip", {}))
        controls += " Move to serve."
        obs = packet(controls, direction="left", stationary=True)
        self.assertEqual(play(obs)[1]["keys"], ["ArrowUp"])
        for balls in ((), (126, 274)):
            obs = packet(controls, direction="left", balls=balls, stationary=True)
            self.assertEqual(play(obs), ("skip", {}))

    def test_incomplete_or_ambiguous_motion(self):
        controls = "Hold Left or Right to move."
        self.assertEqual(play(packet(controls, guards=(21, 220))), ("skip", {}))
        obs = packet(controls)
        obs.frames.pop(0)
        self.assertEqual(play(obs), ("skip", {}))
        for state in (dict(program_left_s=.15), dict(held={"keys": ["ArrowRight"]}),
                      dict(last_action={"frame": 4, "ok": True, "replaced": True})):
            obs = packet(controls)
            for key, value in state.items():
                setattr(obs, key, value)
            self.assertEqual(play(obs), ("skip", {}))


if __name__ == "__main__":
    sys.path[:0] = [str(Path(value).resolve()) for value in sys.argv[1:3]]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    from paddle import paddle_controls
    unittest.main(argv=sys.argv[:1], verbosity=2)
