"""Exercise moving target clicks through the packaged player and organizer SDK."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


SIZE = 360, 240
GOAL = ("Hit five moving golden bullseyes. The gold target changes lanes after every shot. "
        "Clicking a red cross freezes your pointer for 1.5 seconds.")
CONTROLS = "Left-click the gold disc to fire."


def packet(*, goal=GOAL, controls=CONTROLS, positions=(99, 106, 113, 120),
           color="#ffca2c", hazard=None, ornament=False):
    from gga.protocol import Observation

    frames = []
    for tick, x in enumerate(positions, start=-3):
        image = Image.new("RGB", SIZE, "#232534")
        draw = ImageDraw.Draw(image)
        if x is not None:
            draw.ellipse((x - 23, 77, x + 23, 123), fill=color)
            draw.ellipse((x - 5, 95, x + 5, 105), fill="white")
            if ornament and tick == 0:
                # A small dark arc at the rim appears only on the newest frame.
                draw.line((x + 11, 111, x + 14, 108), fill="#681623", width=2)
        if hazard:
            hx, hy = hazard(tick)
            draw.ellipse((hx - 8, hy - 8, hx + 8, hy + 8), fill="#de2434")
        data = BytesIO()
        image.save(data, "JPEG", quality=96, subsampling=0)
        frames.append(((tick + 4) / 20, data.getvalue()))
    info = dict(width=SIZE[0], height=SIZE[1], fps=20, grid_frames=4,
                description=goal, controls=controls)
    return Observation(image=frames[-1][1], elapsed_s=.2, frame=4, frames=frames, info=info)


def play(obs):
    from agent import Agent
    from gga.protocol import tools, validate

    action = Agent().step(obs, tools(*SIZE))
    validate(action.tool, action.params, *SIZE)
    return action


class AimTests(unittest.TestCase):
    def expect_shot(self, obs, x=148):
        action = play(obs)
        self.assertEqual(action.tool, "click")
        self.assertEqual(action.params.get("button", "left"), "left")
        self.assertAlmostEqual(action.params["x"], x, delta=2)
        self.assertAlmostEqual(action.params["y"], 100, delta=2)

    def test_counted_goal_penalty_and_motion(self):
        self.expect_shot(packet(ornament=True, hazard=lambda t: (275 + t * 4, 130)))
        self.expect_shot(packet(positions=(247, 241, 235, 229)), x=205)

    def test_other_colors_shapes_and_controls(self):
        self.expect_shot(packet(color="#22d6db", controls="Click to shoot.",
                                goal="Pop 4 drifting cyan circles and avoid red mines."))
        blue = dict(color="#3991f8", controls="Click the blue disk.",
                    goal="Avoid red Xs. Hit each flying blue target.")
        self.expect_shot(packet(**blue))
        self.assertEqual(play(packet(**blue, hazard=lambda t: (148, 100))).tool, "skip")

    def test_scoring_does_not_override_restrictions(self):
        controls = "Click once to fire."
        goal = "Hit moving gold circles. Each hit earns one point. Score 6 points to win."
        self.expect_shot(packet(controls=controls, goal=goal))
        self.assertEqual(play(packet(controls=controls, goal=goal + " Never shoot gold circles.")).tool, "skip")

    def test_occupied_or_crossing_or_inside(self):
        for hazard in (lambda t: (148, 100), lambda t: (148, 100 + (2 - t) * 14),
                       lambda t: (120 + t * 7, 100)):
            self.assertEqual(play(packet(hazard=hazard)).tool, "skip")

    def test_missing_or_conflicting_bindings(self):
        for controls in ("", "Shoot.", "Click only if the disk is blinking.",
                         "Right-click the gold disc.", "Click the blue disk.",
                         CONTROLS + " Don't click the gold disks.", CONTROLS + " Hold the button."):
            with self.subTest(controls=controls):
                self.assertEqual(play(packet(controls=controls)).tool, "skip")
        for extra in ("Avoid gold discs.", "Shoot red balls.", "Ignore red crosses unless moving.",
                      "Hitting a gold target costs a life.", "Do not shoot."):
            with self.subTest(extra=extra):
                self.assertEqual(play(packet(goal=GOAL + " " + extra)).tool, "skip")

    def test_motion_and_freshness(self):
        for positions in ((100,) * 4, (99, 106, 180, 120), (99, 106, 113, None)):
            self.assertEqual(play(packet(positions=positions)).tool, "skip")
        self.assertEqual(play(packet(color="#22d6db")).tool, "skip")
        for key, value in (("frame", 8), ("held", {"buttons": ["left"]}),
                           ("program_left_s", .2), ("program", [{"keys": ["a"]}])):
            obs = packet()
            setattr(obs, key, value)
            self.assertEqual(play(obs).tool, "skip")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("modules", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    unittest.main(argv=sys.argv[:1], verbosity=2)
