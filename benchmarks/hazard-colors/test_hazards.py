"""Probe the delivered notebook through organizer observations and the public tool catalog."""

from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


def scene(*, crossing="cyan", both=False, swap=False):
    from test_targeting import request

    obs = request()
    obs.info["description"] = "Hit red targets. Avoid green and cyan targets."
    obs.frames = []
    for tick in range(-3, 1):
        image = Image.new("RGB", (320, 180), "#202835")
        draw = ImageDraw.Draw(image)

        def disc(x, y, radius, fill):
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)

        disc(96 + 8 * tick, 60, 13, "#e63535")
        disc(220 - 4 * tick, 126, 8, "#e63535")
        colors = {"green": "#25ce53", "cyan": "#20d6df"}
        if swap and tick == 0:
            colors["green"], colors["cyan"] = colors["cyan"], colors["green"]
        for name, color in colors.items():
            if name == crossing:
                # The large target reaches (128, 60) at +4. This color
                # occupies the click at +2, clear of it at both endpoints.
                disc(128, 60 + (2 - tick) * 11, 8, color)
            elif both:
                disc(176 + 7 * tick, 126, 8, color)
            else:
                disc(32 if name == "green" else 275, 135, 8, color)
        data = BytesIO()
        image.save(data, "JPEG", quality=92)
        obs.frames.append(((tick + 4) / 20, data.getvalue()))
    obs.image = obs.frames[-1][1]
    return obs


class HazardTests(unittest.TestCase):
    def play(self, obs):
        from agent import Agent
        from probe import decide

        return decide(Agent(), obs)

    def check_target(self, obs, point):
        action = self.play(obs)
        self.assertEqual(action["tool"], "click")
        for axis, expected in zip(("x", "y"), point):
            self.assertAlmostEqual(action["params"][axis], expected, delta=2)

    def test_different_color_crosses_first_or_second(self):
        for color in ("green", "cyan"):
            self.check_target(scene(crossing=color), (204, 126))
            self.assertEqual(self.play(scene(crossing=color, both=True))["tool"], "skip")

    def test_track_cannot_change_color(self):
        self.check_target(scene(crossing=None), (128, 60))
        self.assertEqual(self.play(scene(crossing=None, swap=True))["tool"], "skip")

    def test_lists_and_split_clauses(self):
        for brief in ("Avoid green targets. Never hit cyan targets.",
                      "Ignore cyan targets or green targets.",
                      "Do not click the green, blue, or cyan targets.",
                      "Avoid the cyan and green targets. Ignore green targets."):
            for field in ("description", "controls"):
                with self.subTest(brief=brief, field=field):
                    obs = scene()
                    obs.info["description"] = "Hit red targets."
                    obs.info[field] += " " + brief
                    self.check_target(obs, (204, 126))

    def test_incomplete_or_conflicting_instruction(self):
        for extra in ("Avoid cyan too.", "Avoid green and cyan.", "Avoid red or cyan targets.",
                      "Hit green targets.", "Ignore cyan targets if moving.", "Right click to shoot."):
            obs = scene()
            obs.info["controls"] += " " + extra
            self.assertEqual(self.play(obs)["tool"], "skip")

    def test_control_prohibition_survives_icon(self):
        from probe import icon

        for text in ("Ignore red targets.", "Hit blue targets.", "Ignore cyan targets if moving."):
            self.assertEqual([a["tool"] for a in icon(text)], ["skip"] * 3)
        self.assertEqual([a["tool"] for a in icon("Ignore cyan targets.")], ["click", "skip", "click"])

    def test_insufficient_or_busy(self):
        for issue in ("stale", "button", "program", "corrupt"):
            obs = scene()
            if issue == "stale":
                obs.frame += 4
            elif issue == "button":
                obs.held = {"buttons": ["left"]}
            elif issue == "program":
                obs.program_left_s = .15
            else:
                obs.frames[0] = (.05, b"corrupt")
            self.assertEqual(self.play(obs)["tool"], "skip")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("build", "kit", "benchmarks"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.build.resolve() / "modules"), str(args.kit.resolve()),
                    str(Path(__file__).resolve().parent)] + [
        str(args.benchmarks.resolve() / name) for name in (
            "pointer-openings", "directed-drags", "unfamiliar-game-coverage",
            "target-exclusions", "clear-shots")]
    suite = unittest.defaultTestLoader.loadTestsFromNames(
        ["__main__.HazardTests", "test_opening", "test_exclusions", "test_targeting", "test_selection"])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)
