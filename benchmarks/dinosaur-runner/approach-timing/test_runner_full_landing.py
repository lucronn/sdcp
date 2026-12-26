import unittest
from io import BytesIO
from types import SimpleNamespace

from PIL import Image, ImageDraw

from agent import Runner, runner_objects


def picture(head, obstacle):
    image = Image.new("RGB", (384, 280), "white")
    draw = ImageDraw.Draw(image)
    draw.line((0, 124, 383, 124), fill="black", width=2)
    draw.rectangle((19, head, 44, head + 21), fill="black")
    if obstacle is not None:
        draw.rectangle((obstacle, 108, obstacle + 15, 123), fill="black")
    return image


def decision(heads=(44, 55, 70), *, since_jump=.55, previous_x=158, current_x=105):
    runner = Runner("Space")
    runner.floor, runner.previous = runner_objects(picture(39, previous_x))
    runner.previous_time = .8
    runner.anchor, runner.actor_size = 32, (26, 22)
    runner.last_jump = 1 - since_jump
    frames = []
    for n, y in enumerate(heads):
        image = picture(y, current_x)
        buffer = BytesIO()
        image.save(buffer, format="JPEG")
        frames.append(((18 + n) / 20, buffer.getvalue()))
    obs = SimpleNamespace(elapsed_s=1, info={"fps": 20, "grid_frames": 4}, frames=frames)
    return runner.decide(picture(heads[-1], current_x), obs)


class FullJumpLanding(unittest.TestCase):
    def test_confirmed_landing_and_approach_queue_the_next_jump(self):
        self.assertEqual(decision(), ("sequence", {"steps": [
            {"keys": ["Space"], "duration_frames": 8}, {"keys": [], "duration_frames": 0}
        ]}))

    def test_incomplete_descent_recovery_and_motion_are_required(self):
        for kwargs in (dict(heads=(70, 55, 44)), dict(heads=(70,)),
                       dict(since_jump=.35), dict(since_jump=.9),
                       dict(previous_x=105), dict(current_x=None)):
            with self.subTest(kwargs=kwargs):
                self.assertEqual(decision(**kwargs), ("skip", {}))
