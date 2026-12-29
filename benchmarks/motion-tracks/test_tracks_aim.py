"""Verify moving click subjects, neighboring hues and exclusions through the SDK."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


SIZE = 360, 224
CONTROLS = "Left-click the green kite once per appearance. Lead it slightly."
GOAL = "Snag the moving green kite. A new one appears after each catch. Red X buoys disable your launcher."


def shade(hue):
    return Image.new("HSV", (1, 1), (hue, 215, 236)).convert("RGB").getpixel((0, 0))


def packet(controls=CONTROLS, goal=GOAL, *, hue=110, ring=False, stationary=False,
           crossing=False, hazard=250, second=None, offset=0, absent=None, lamps=0):
    frames = []
    for tick in range(1, 5):
        image = Image.new("RGB", SIZE, "#242339")
        draw = ImageDraw.Draw(image)
        # The scoreboard has a larger sample of the nominal color than the subject.
        draw.ellipse((236, 5, 282, 51), fill=shade(84))
        for i in range(lamps):
            draw.ellipse((8 + i * 11, 11, 15 + i * 11, 18), fill=shade(hue))
        x, y = (95, 94) if stationary else (71 + tick * 6 + offset, 86 + tick * 2)
        if tick != absent:
            shape = (x - 15, y - 15, x + 15, y + 15)
            if ring:
                draw.ellipse(shape, outline=shade(hue), width=2)
            else:
                draw.ellipse(shape, fill=shade(hue))
        if second is not None:
            other = 240 - tick * 6
            draw.ellipse((other - 12, 136, other + 12, 160), fill=shade(second))
        hx, hy = (119 + offset, 18 + tick * 14) if crossing else (304, 170)
        draw.ellipse((hx - 11, hy - 11, hx + 11, hy + 11), fill=shade(hazard))
        for d in (-5, 5):
            draw.line((hx - 5, hy - d, hx + 5, hy + d), fill="white", width=2)
        data = BytesIO()
        image.save(data, format="JPEG", quality=95, subsampling=0)
        frames.append((tick / 20, data.getvalue()))
    info = dict(controls=controls, description=goal, width=SIZE[0], height=SIZE[1], fps=20, grid_frames=4)
    return Observation(frame=4, elapsed_s=.2, image=frames[-1][1], frames=frames, info=info)


def play(obs):
    answer = Agent().step(obs, tools(*SIZE))
    validate(answer.tool, answer.params, *SIZE)
    return answer


class AimTracks(unittest.TestCase):
    def check_shot(self, controls=CONTROLS, goal=GOAL, **options):
        shot = play(packet(controls, goal, **options))
        self.assertEqual(shot.tool, "click")
        self.assertEqual(shot.params.get("button", "left"), "left")
        self.assertAlmostEqual(shot.params["x"], 119 + options.get("offset", 0), delta=2)
        self.assertAlmostEqual(shot.params["y"], 102, delta=2)
        self.assertEqual(play(packet(controls, goal, crossing=True, **options)).tool, "skip")

    def test_feedback_and_incidental_phrases_in_either_field(self):
        aside = " Paper streamers flutter in a breeze."
        for noun in ("kite", "zeppelin", "marble"):
            controls = CONTROLS.replace("kite", noun)
            goal = GOAL.replace("kite", noun)
            with self.subTest(noun=noun):
                self.check_shot(controls, goal + aside)
                self.check_shot(goal, controls + aside, offset=35)

    def test_counts_describe_repeated_shots_and_do_not_hide_exclusions(self):
        for controls, goal in (
            ("Click the moving green zeppelin once per hit.", "Pick off the green zeppelin for a point."),
            ("Left-click the green moth to earn two marks per tag.", "Catch the flying green moth six times."),
            ("LMB: tag the moving green seal.", "Every hit on the green seal lights one lamp."),
            ("Click once on the green feather.", "Pluck the green feather. After each pick it jumps elsewhere."),
            ("Aim with the mouse. Left click to fire.", "Hit the moving green tumbleweed eight times."),
            ("Left mouse button: shoot.", "Pick the wandering green apple."),
        ):
            with self.subTest(controls=controls):
                self.check_shot(controls, goal + " Red sentries briefly block the slingshot.")

    def test_penalty_mark_and_prohibition_exclude_the_same_color(self):
        for warning in ("A red X delays your next shot.", "Don't touch the red spiky knots.",
                        "Hitting a red seal deducts one point.", "Stay clear of red mines.",
                        "Red traps disable firing.", "The red gems are forbidden."):
            with self.subTest(warning=warning):
                goal = "Gather the green kite. " + warning
                self.assertEqual(target_colors(CONTROLS, goal, COLOR_NAME), ("green", "red"))
                self.check_shot(CONTROLS, goal, hazard=243)

    def test_simultaneous_exclusions(self):
        goal = GOAL + " Never hit the blue circles."
        self.assertEqual(target_colors(CONTROLS, goal, COLOR_NAME), ("green", ("red", "blue")))
        self.check_shot(goal=goal, hazard=154)

    def test_neighboring_colors_and_hollow_tracks(self):
        for name, hue in (("green", 110), ("purple", 211), ("teal", 126), ("cyan", 109)):
            with self.subTest(name=name):
                self.check_shot(CONTROLS.replace("green", name), GOAL.replace("green", name),
                                hue=hue, ring=True)
        # Literal instructions can also fail to resolve a track on the first color pass.
        self.check_shot("Click the green circle.", "Hit the moving green circle. Avoid red traps.", ring=True)

    def test_same_color_score_strip_never_supplies_motion(self):
        self.check_shot(lamps=18)
        self.assertEqual(play(packet(lamps=18, stationary=True)).tool, "skip")
        self.assertEqual(play(packet(lamps=18, second=100)).tool, "skip")

    def test_mismatch_competition_and_stationary_scoreboard(self):
        for options in (dict(stationary=True), dict(second=110), dict(second=80),
                        dict(hue=134), dict(hue=158), dict(absent=1), dict(absent=4)):
            with self.subTest(options=options):
                self.assertEqual(play(packet(**options)).tool, "skip")
        for word in ("mint", "teal", "cyan", "green"):
            extra = f" Avoid the {word} discs."
            self.assertEqual(play(packet(goal=GOAL + extra)).tool, "skip")

    def test_no_action_from_feedback_description_or_prohibition(self):
        for controls in ("Never click the green kite.", "Aim with the mouse.", "A click lights a lamp.",
                         "Right-click the green kite.", "Double click the green kite.",
                         "Click and hold the green kite.", "Move the mouse to aim.",
                         "The first click starts play.", "Clicking a red disc blocks your next shot."):
            with self.subTest(controls=controls):
                self.assertEqual(play(packet(controls)).tool, "skip")

    def test_contradictions_and_uncorroborated_names(self):
        for goal in ("Collect the blue kite.", "Catch the green drone.", "A point per hit.",
                     "A green kite disables firing.", "Click the red mines.", "Never touch green kites.",
                     "Every hit on the green feather earns one point.", "Catch a kite."):
            with self.subTest(goal=goal):
                self.assertEqual(play(packet(goal=goal)).tool, "skip")
        for tail in ("Avoid green mines.", "Collect the moving green drone.", "Do not click.",
                     "The green kite is a trap.", "It is dangerous.", "This action has a penalty.",
                     "Only target the second one.", "The first one is forbidden.", "Press Space to start.",
                     "Each hit on the blue kite lights a lamp.", "Follow the red buoy."):
            with self.subTest(tail=tail):
                self.assertEqual(play(packet(goal=GOAL + " " + tail)).tool, "skip")

    def test_qualifiers_cannot_be_discarded_as_asides(self):
        for suffix in (" only if safe", " once per beep", " when it flashes", " while lit", " after the bell",
                       " unless it glows", " as long as the path is clear", " except at night",
                       " or click the blue circle", " with the right mouse button", " and hold the button"):
            with self.subTest(suffix=suffix):
                self.assertEqual(play(packet("Click the green kite" + suffix + ".")).tool, "skip")
                self.assertEqual(play(packet(goal=GOAL[:-1] + suffix + ".")).tool, "skip")

    def test_fresh_evidence_and_idle_input_required(self):
        for name, value in (("held", {"buttons": ["left"]}), ("held", {"keys": ["d"]}),
                            ("program_left_s", .3), ("program", [{"buttons": ["right"]}]),
                            ("program", [{"keys": ["a"]}]), ("frame", 8)):
            obs = packet()
            setattr(obs, name, value)
            self.assertEqual(play(obs).tool, "skip")
        obs = packet()
        obs.frames.pop(1)
        self.assertEqual(play(obs).tool, "skip")
        obs = packet()
        obs.frames[1] = (.1, b"corrupt")
        self.assertEqual(play(obs).tool, "skip")


if __name__ == "__main__":
    sys.path[:0] = [str(Path(path).resolve()) for path in sys.argv[1:3]]
    from agent import Agent, COLOR_NAME
    from gga.protocol import Observation, tools, validate
    from targeting import target_colors
    unittest.main(argv=sys.argv[:1], verbosity=2)
