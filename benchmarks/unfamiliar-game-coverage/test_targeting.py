"""Check the packaged entry point, ambiguous tracks and late observations."""
from io import BytesIO
from unittest import TestCase, main
from unittest.mock import patch

from PIL import Image, ImageDraw

import agent
from gga.protocol import Observation, tools
import targeting


def picture(x):
    image = Image.new("RGB", (320, 180), "black")
    draw = ImageDraw.Draw(image)
    draw.rectangle((x - 8, 72, x + 8, 88), fill="red")
    data = BytesIO()
    image.save(data, "JPEG")
    return data.getvalue()


def request():
    frames = [(n / 20, picture(80 + n * 5)) for n in range(1, 5)]
    info = dict(width=320, height=180, description="Hit the moving red targets.",
                controls="Left click to shoot.", fps=20, grid_frames=4)
    return Observation(image=frames[-1][1], frame=4, frames=frames, elapsed_s=.2, info=info)


class TrackingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.player = agent.Agent()
        cls.tools = tools(320, 180)

    def test_fresh_motion_then_stale_and_reset(self):
        obs = request()
        reply = self.player.step(obs, self.tools)
        self.assertEqual(reply.tool, "click")
        self.assertAlmostEqual(reply.params["x"], 120, delta=2)
        self.assertAlmostEqual(reply.params["y"], 80, delta=2)
        obs.frame, obs.elapsed_s = 12, .60
        self.assertEqual(self.player.step(obs, self.tools).tool, "skip")
        new = request()
        new.frames = new.frames[-1:]
        self.assertEqual(self.player.step(new, self.tools).tool, "skip")

    def test_motion_requires_a_consistent_middle_and_endpoint(self):
        for at, image in ((2, picture(150)), (0, b"corrupt")):
            obs = request()
            obs.frames[at] = (obs.frames[at][0], image)
            self.assertEqual(self.player.step(obs, self.tools).tool, "skip")
        obs = request()
        obs.info["width"] = 100
        self.assertEqual(self.player.step(obs, self.tools).tool, "skip")

    def test_crossing_tracks_and_offscreen_fit(self):
        now = [(270, 60, 10)]
        prior = [(225, 60, 10)]
        middle = [(255, 60, 10)]
        self.assertIsNone(targeting.intercept([prior, middle, now], (1, 3, 4), 4, (320, 180)))
        prior.append((240, 60, 10))
        middle.append((260, 60, 10))
        self.assertIsNone(targeting.intercept([prior, middle, now], (1, 3, 4), 4, (480, 180)))

    def test_established_planner_keeps_the_turn(self):
        obs = request()
        obs.info["description"] = "Click the single tile with a different shade of color."
        obs.info["controls"] = "Click a tile."
        with patch.object(targeting, "target_action", side_effect=AssertionError("stole a turn")):
            self.player.step(obs, self.tools)
        self.assertIsNotNone(self.player.unfamiliar.shade)


if __name__ == "__main__":
    main()
