"""Exercise whole launch commands, conflicting labels and the first board turn."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


START = "press_key", {"key": "Space"}
WAIT = "skip", {}


def printed(*lines):
    image = Image.new("RGB", (640, 400), "#112233")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=32)
    for index, line in enumerate(lines):
        draw.text((320, 200 + 60 * index), line, anchor="mm", fill="white", font=font)
    buf = BytesIO()
    image.save(buf, "JPEG", quality=92)
    return buf.getvalue()


class KeyTests(unittest.TestCase):
    def check_keys(self, expected, *lines):
        with self.subTest(lines=lines):
            jpeg = printed(*lines)
            keys = [key for key in ("Space", "Enter") if agent.key_prompt(jpeg, key)]
            self.assertEqual(keys, [expected] if expected else [])

    def test_recorded_and_recoded_commands(self):
        for game in ("runner", "discs"):
            first = packet(game, 4, "trial")
            self.assertEqual(first.image, packet(game, 4).image)
            self.assertTrue(all(jpeg == first.image for _, jpeg in first.frames))
            for quality in (None, *stability["QUALITIES"]):
                with self.subTest(game=game, quality=quality):
                    obs = deepcopy(first)
                    if quality:
                        obs.image = stability["encode"](first.image, quality)
                        obs.frames = [(stamp, obs.image) for stamp, _ in obs.frames]
                    prompts = agent.key_prompt(obs.image, "Space", positions=True)
                    self.assertEqual(len(prompts), 1)
                    self.assertFalse(agent.key_prompt(obs.image, "Enter"))
                    self.assertEqual(step(agent.Agent(), obs), START)

    def test_command_verbs(self):
        for key in ("Space", "Enter"):
            for verb in ("start", "begin", "play"):
                self.check_keys(key, f"Press {key} to {verb}")

    def test_status_in_key_slot(self):
        for word in ("Speed", "Stage", "Score", "Press", "Start", "Pause", "Reset"):
            self.check_keys(None, f"Press {word} to start")

    def test_unrelated_status(self):
        for word in ("Timer", "Speed", "Stage", "Score", "Reset"):
            self.check_keys("Space", "Press Space to start", word)

    def test_competing_lines(self):
        for line in ("Enter", "Press Enter", "Press Enter to begin", "Enter or Space"):
            self.check_keys(None, "Press Space to start", line)

    def test_alternatives_and_incomplete_choices(self):
        for caption in ("Press Enter or Space", "Press Space or Enter to start",
                        "Press Space to start or Enter", "Press Space or Return to start", "Press Space or ???"):
            self.check_keys(None, caption)

    def test_disagreement_or_restriction(self):
        for game in ("runner", "discs"):
            for change in ("Enter", "Do not press Space.", "Press Enter to play.", "Wait until the light is green."):
                with self.subTest(game=game, change=change):
                    obs = packet(game, 4)
                    if change == "Enter":
                        obs.info["controls"] = obs.info["controls"].replace("Space", "Enter")
                    else:
                        obs.info["controls"] += " " + change
                    self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_missing_or_changing_evidence(self):
        for game in ("runner", "discs"):
            for fault in ("missing", "stale", "changed", "held"):
                with self.subTest(game=game, fault=fault):
                    obs = packet(game, 4)
                    if fault == "missing":
                        obs.frames.clear()
                    elif fault == "stale":
                        obs.frames[-1] = (0, obs.image)
                    elif fault == "changed":
                        obs.frames[0] = (obs.frames[0][0], packet(game, 12).image)
                    else:
                        obs.held["keys"] = ["Space"]
                    self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_board_release(self):
        player = agent.Agent()
        self.assertEqual(step(player, packet("discs", 4)), START)
        self.assertEqual(step(player, packet("discs", 8)), WAIT)
        tool, point = step(player, packet("discs", 12))
        self.assertEqual(tool, "click")
        reference = packet("discs", 20).program[0]
        self.assertEqual(reference["buttons"], ["left"])
        for axis in ("x", "y"):
            self.assertAlmostEqual(point[axis], reference[axis], delta=2)

    def test_board_requires_receipt_and_settled_view(self):
        for fault in ("failed", "missing", "held", "unchanged", "moving"):
            with self.subTest(fault=fault):
                first, receipt, play = (packet("discs", frame) for frame in (4, 8, 12))
                if fault == "failed":
                    receipt.last_action["ok"] = False
                elif fault == "missing":
                    receipt.last_action = {}
                elif fault == "held":
                    play.held["keys"] = ["Space"]
                elif fault == "unchanged":
                    play.image = first.image
                    play.frames = [(stamp, first.image) for stamp, _ in play.frames]
                else:
                    play.frames[0] = play.frames[0][0], first.image
                player = agent.Agent()
                self.assertEqual(step(player, first), START)
                self.assertEqual(step(player, receipt), WAIT)
                self.assertEqual(step(player, play), WAIT)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    root = Path(__file__).resolve().parents[1]
    camera = run_path(str(root / "ground/test_board.py"),
                      init_globals=dict(args=args, Observation=Observation, tools=tools, validate=validate))
    packet, step = camera["packet"], camera["step"]
    stability = run_path(str(root / "resolve/caption_stability.py"))
    result = unittest.main(argv=["key"], verbosity=2, exit=False).result
    successful = result.wasSuccessful() and result.testsRun == 10 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "directed.py", "targeting.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, successful=successful), indent=2), file=stream)
    if not successful:
        sys.exit(1)
