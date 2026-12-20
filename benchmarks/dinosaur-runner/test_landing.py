import unittest
from io import BytesIO
from types import SimpleNamespace

from agent import returning_to_ground
from PIL import Image, ImageDraw


def sky(y):
    image = Image.new("RGB", (384, 280), "white")
    if y is not None:
        ImageDraw.Draw(image).rectangle((29, y, 43, y + 12), fill="black")
    return image


def observation(ys):
    frames = []
    for stamp, y in zip((0.9, 0.95, 1), ys):
        buffer = BytesIO()
        sky(y).save(buffer, format="JPEG")
        frames.append((stamp, buffer.getvalue()))
    return SimpleNamespace(
        elapsed_s=1, info={"fps": 20, "grid_frames": 4}, frames=frames
    )


class VisibleLanding(unittest.TestCase):
    def test_downward_motion_has_to_reach_ground_inside_the_input_queue(self):
        for ys, expected in [
            ((51, 56, 66), True),
            ((64, 59, 53), False),
            ((45, 46, 48), False),
            ((51, 55, 59), False),
            ((None, 56, 66), False),
            ((51, None, 66), False),
        ]:
            self.assertEqual(
                returning_to_ground(sky(ys[-1]), observation(ys), 36, 28, 23, 124),
                expected,
                ys,
            )

    def test_missing_or_irregular_pictures_cannot_support_a_landing(self):
        obs = observation((51, 56, 66))
        obs.frames[0] = (0.80, obs.frames[0][1])
        self.assertFalse(returning_to_ground(sky(66), obs, 36, 28, 23, 124))
        obs.frames = []
        self.assertFalse(returning_to_ground(sky(66), obs, 36, 28, 23, 124))
