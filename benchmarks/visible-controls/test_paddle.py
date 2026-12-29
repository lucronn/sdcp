"""Check the keys and actual image-based decisions for a one-paddle court."""
from io import BytesIO
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw


def picture(ball_y, guards, horizontal_rate):
    frame = Image.new("RGB", (480, 300), "#112233")
    draw = ImageDraw.Draw(frame)
    for x in guards:
        draw.rectangle((x, 125, x + 9, 184), fill="yellow")
    x = 246 + horizontal_rate * (ball_y - 78)
    draw.ellipse((x, ball_y, x + 14, ball_y + 14), fill="white")
    buf = BytesIO()
    frame.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def observed(guards=(20,), horizontal_rate=2):
    frames = [(n / 20, picture(90 - n * 3, guards, horizontal_rate)) for n in range(1, 5)]
    return SimpleNamespace(frame=4, elapsed_s=.2, frames=frames, image=frames[-1][1],
                           held={}, last_action={}, program=[], program_left_s=0,
                           info=dict(width=480, height=300, fps=20, grid_frames=4))


class PaddleChecks(unittest.TestCase):
    def test_axes(self):
        for side, keys in (("left", ("ArrowUp", "ArrowDown")),
                           ("right", ("ArrowUp", "ArrowDown")),
                           ("top", ("ArrowLeft", "ArrowRight")),
                           ("bottom", ("ArrowLeft", "ArrowRight"))):
            goal = f"Use the {side} paddle to return a ball."
            for controls in ("/".join(keys), "Hold " + " or ".join(reversed(keys)) + "."):
                self.assertEqual(paddle_controls(controls, goal), (side, keys))

    def test_unbound(self):
        goal = "Bounce the ball off the left paddle."
        for controls in ("ArrowUp", "Do not use ArrowUp/ArrowDown.",
                         "ArrowUp and ArrowDown change the volume.",
                         "ArrowUp moves down. ArrowDown moves up.",
                         "ArrowDown or ArrowLeft", "ArrowLeft/ArrowRight",
                         "Use ↑ or ↓. The arrow keys are disabled."):
            with self.subTest(controls=controls):
                self.assertIsNone(paddle_controls(controls, goal))
        self.assertIsNone(paddle_controls("↑ / ↓", "Return the ball with the right or left paddle."))

    def test_motion_and_unknown_side(self):
        binding = paddle_controls("Slide with ↑ or ↓.", "Return the ball with your paddle.")
        self.assertEqual(binding, (None, ("ArrowUp", "ArrowDown")))
        for guards in ((), (20, 445), (20,)):
            player = PaddlePlayer(binding)
            tool, args = player.decide(observed(guards), game_thumbnail, component_boxes)
            if len(guards) == 1:
                self.assertEqual(tool, "hold_keys")
                self.assertEqual(args["keys"], ["ArrowUp"])
                self.assertGreater(args["duration_ms"], 0)
                self.assertLessEqual(args["duration_ms"], 150)
            else:
                self.assertEqual((tool, args), ("skip", {}))

    def test_missing_motion_and_busy_inputs(self):
        player = PaddlePlayer(("left", ("ArrowUp", "ArrowDown")))
        # At equal horizontal and vertical speeds the rebound reaches the
        # current paddle. Following the ball's present height would miss.
        centered = observed(horizontal_rate=1)
        self.assertEqual(player.decide(centered, game_thumbnail, component_boxes), ("skip", {}))
        obs = observed()
        obs.frames = obs.frames[-1:]
        self.assertEqual(player.decide(obs, game_thumbnail, component_boxes), ("skip", {}))
        for state in (dict(keys=["Control"]), dict(buttons=["left"])):
            obs = observed()
            obs.held = state
            self.assertEqual(player.decide(obs, game_thumbnail, component_boxes), ("skip", {}))

    def test_decoration_and_boundaries(self):
        image = Image.new("RGB", (256, 320), "#263947")
        draw = ImageDraw.Draw(image)
        draw.rectangle((96, 270, 147, 279), fill="orange")
        draw.rectangle((115, 308, 128, 310), fill="orange")
        for x in (35, 218):
            draw.rectangle((x, 24, x + 3, 296), fill="#e3efeb")
        draw.ellipse((132, 153, 145, 166), fill="#ee4040")
        draw.ellipse((152, 134, 162, 144), fill="#ac4949")
        guards, balls = edge_objects(image, component_boxes)
        self.assertEqual([guard.width for guard in guards], [52])
        self.assertEqual(len(balls), 1)
        self.assertEqual(long_rails(image.convert("L"), guards[0]), (38.5, 217.5))
        draw.rectangle((187, 24, 190, 296), fill="#e3efeb")
        self.assertIsNone(long_rails(image.convert("L"), guards[0]))


if __name__ == "__main__":
    sys.path[:0] = [str(Path(p).resolve()) for p in sys.argv[1:]]
    from agent import component_boxes, game_thumbnail
    from paddle import PaddlePlayer, edge_objects, long_rails, paddle_controls
    unittest.main(argv=["test_paddle"])
