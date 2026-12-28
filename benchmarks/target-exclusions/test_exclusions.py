"""Exercise the notebook's shared instruction reader and actual SDK dispatch."""
from io import BytesIO
import unittest

from PIL import Image, ImageDraw

import agent
from gga.protocol import tools, validate
import targeting
import test_opening
import test_targeting


CONTROLS = "Left click to shoot."
GOAL = "Hit the moving red targets."
AVOID = "Avoid green targets."


def scene(green, red=None):
    obs = test_targeting.request()
    obs.info.update(description=GOAL + " " + AVOID, controls=CONTROLS)
    obs.frames = []
    for i, (x, y) in enumerate(green):
        frame = Image.new("RGB", (320, 180), "#202835")
        draw = ImageDraw.Draw(frame)
        rx = red[i] if red else 65 + i * 5
        draw.ellipse((rx - 8, 72, rx + 8, 88), fill="#e63535")
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill="#25ce53")
        buf = BytesIO()
        frame.save(buf, "JPEG", quality=92)
        obs.frames.append(((i + 1) / 20, buf.getvalue()))
    obs.image = obs.frames[-1][1]
    return obs


def play(obs, player=None):
    size = obs.info["width"], obs.info["height"]
    result = (player or agent.Agent()).step(obs, tools(*size))
    validate(result.tool, result.params, *size)
    return result


class ExclusionTests(unittest.TestCase):
    def test_reading_order_and_both_fields(self):
        for goal, controls in (
            (AVOID + " " + GOAL, CONTROLS),
            (GOAL, "Never shoot green targets. " + CONTROLS),
            (GOAL, CONTROLS + " Do not click the green targets."),
            ("IGNORE THE GREEN TARGETS!", "Click the red targets."),
            ("Hit red balls. Don't shoot green balls.", "Use the left mouse button."),
        ):
            with self.subTest(goal=goal, controls=controls):
                self.assertEqual(targeting.target_colors(controls, goal, agent.COLOR_NAME), ("red", "green"))
                self.assertEqual(targeting.requested_color(controls, goal, agent.COLOR_NAME), "red")

    def test_conflicts_and_unknown_terms(self):
        for goal, controls in (
            (GOAL + " Avoid red targets.", CONTROLS),
            (GOAL + " Never click red targets. " + AVOID, CONTROLS),
            (GOAL + " Shoot green targets.", CONTROLS),
            (GOAL + " Avoid green targets unless they flash.", CONTROLS),
            ("Never hit red targets. " + AVOID, CONTROLS),
            (GOAL, "Do not click green targets."),
            (GOAL + " " + AVOID, "Right click to shoot."),
            (GOAL + " " + AVOID, "Double click to shoot."),
            (GOAL + " " + AVOID, "Click and hold."),
            (GOAL + " " + AVOID, "Drag each target to a box."),
            ("Click red targets in order. " + AVOID, CONTROLS),
            (GOAL + " " + AVOID + " Avoid blue too.", CONTROLS),
        ):
            with self.subTest(goal=goal, controls=controls):
                self.assertIsNone(targeting.requested_color(controls, goal, agent.COLOR_NAME))

    def test_moving_decoy_and_separate_paths(self):
        obs = scene([(140 - 5 * i, 120) for i in range(4)])
        shot = play(obs)
        self.assertEqual(shot.tool, "click")
        self.assertAlmostEqual(shot.params["x"], 100, delta=2)
        self.assertAlmostEqual(shot.params["y"], 80, delta=2)

    def test_occupied_impact(self):
        obs = scene([(100, 80)] * 4)
        self.assertEqual(play(obs).tool, "skip")

    def test_converging_paths(self):
        obs = scene([(135 - i * 5, 80) for i in range(4)])
        self.assertEqual(play(obs).tool, "skip")
        obs.info["description"] = GOAL
        self.assertEqual(play(obs).tool, "click")

    def test_wide_excluded_objects_cover_the_click(self):
        for left, step, height in ((95, 0, 20), (130, -5, 20), (95, 0, 11)):
            obs = test_targeting.request()
            obs.info.update(description=GOAL + " " + AVOID, controls=CONTROLS)
            frames = []
            for i in range(4):
                frame = Image.new("RGB", (320, 180), "#202835")
                draw = ImageDraw.Draw(frame)
                x = 65 + i * 5
                draw.ellipse((x - 8, 72, x + 8, 88), fill="#e63535")
                edge = left + i * step
                top = 80 - height // 2
                draw.rectangle((edge, top, edge + 39, top + height - 1), fill="#25ce53")
                buf = BytesIO()
                frame.save(buf, "JPEG", quality=92)
                frames.append(((i + 1) / 20, buf.getvalue()))
            obs.frames = frames
            obs.image = frames[-1][1]
            with self.subTest(left=left, step=step, height=height):
                self.assertEqual(play(obs).tool, "skip")
                obs.info["description"] = GOAL
                self.assertEqual(play(obs).tool, "click")

    def test_ambiguous_motion(self):
        obs = scene([(180, 120)] * 4, red=[65, 70, 120, 80])
        self.assertEqual(play(obs).tool, "skip")

    def test_stale_or_occupied(self):
        for kind in ("clock", "expired", "button", "pending", "corrupt"):
            obs = scene([(160, 120)] * 4)
            if kind == "clock":
                obs.frame = 8
            if kind == "expired":
                obs.image = obs.frames[1][1]
            if kind == "button":
                obs.held = {"buttons": ["left"]}
            if kind == "pending":
                obs.program_left_s = .1
            if kind == "corrupt":
                obs.frames[0] = (.05, b"corrupt")
            with self.subTest(kind=kind):
                self.assertEqual(play(obs).tool, "skip")

    def test_opening_uses_same_exclusion(self):
        player = agent.Agent()
        for frame, expected in ((4, "press_key"), (8, "skip"), (12, "click")):
            obs = test_opening.packet(frame, title="plain" if frame == 4 else None,
                                      receipt=test_opening.applied() if frame == 8 else None)
            obs.info["description"] = GOAL + " " + AVOID
            self.assertEqual(play(obs, player).tool, expected)

    def test_drag_reader_still_accepts_jpeg(self):
        jpeg = test_targeting.picture(80)
        found = targeting.centers(jpeg, (320, 180), "red", agent.hue_mask, agent.component_boxes)
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0][0], 80, delta=1)
