"""Check a keyboard launch and subsequent gravity-board moves on the SDK camera."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageChops, ImageDraw, ImageFont


ENTER = "press_key", {"key": "Enter"}
WAIT = "skip", {}
TURN = "Click a column to drop a token."
GOAL = ("You take the opening turn. Connect four of your pieces in a line "
        "horizontally, vertically or diagonally.")


def packet(number, role="proof"):
    folder = args.lab / "pairs" / ("columns-" + role)
    index = number // 4 - 1
    picture = json.loads((folder / "pictures.json").read_bytes())[index]
    row = json.loads((folder / "camera-requests.jsonl").read_text().splitlines()[index])
    assert row["frame"] == picture["frame"] == number and not row["history"]

    def jpeg(digest):
        data = (folder / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    frames = [(t, jpeg(key)) for t, key in picture["recent"]]
    assert frames[-1][1] == jpeg(picture["image"])
    return Observation(frame=number, image=frames[-1][1], frames=frames,
                       held=picture["held"], elapsed_s=picture["seconds"], **row["fields"])


def step(player, obs):
    size = obs.info["width"], obs.info["height"]
    reply = player.step(obs, tools(*size))
    return reply.tool, validate(reply.tool, reply.params, *size)


def replace_image(obs, data):
    obs.image = data
    obs.frames = [(t, data) for t, _ in obs.frames]
    return obs


def caption(*, at=(30, 318), scale=1, inverted=False, suffix=None, competing=False, damaged=False):
    # Keep the native letterforms and rack. Move just the key panel into a blank margin.
    with Image.open(BytesIO(packet(4).image)) as src:
        image = src.convert("RGB")
    panel = image.crop((30, 318, 201, 366))
    image.paste(image.getpixel((20, 340)), (0, 33, 223, 400))
    if suffix is not None:
        draw = ImageDraw.Draw(panel)
        draw.rectangle((78, 8, 165, 42), fill=panel.getpixel((85, 15)))
        draw.text((93, 25), suffix, font=ImageFont.load_default(size=15), fill="white", anchor="lm")
    if damaged:
        ImageDraw.Draw(panel).rectangle((37, 10, 65, 40), fill=panel.getpixel((85, 15)))
    if inverted:
        panel = ImageChops.invert(panel)
    if at:
        image.paste(panel.resize(tuple(round(v * scale) for v in panel.size)), at)
    if competing:
        ImageDraw.Draw(image).text((32, 180), "Space", font=ImageFont.load_default(size=28), fill="#141414")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=94)
    return buf.getvalue()


class ColumnLaunch(unittest.TestCase):
    def assert_center(self, result):
        tool, point = result
        self.assertEqual(tool, "click")
        self.assertTrue(398 < point["x"] < 450 and 60 < point["y"] < 372, point)

    def test_recorded_preview_and_release(self):
        opening = packet(4, "trial")
        self.assertEqual(opening.image, packet(4).image)
        self.assertTrue(agent.key_prompt(opening.image, "Enter"))
        self.assertFalse(agent.key_prompt(opening.image, "Space"))
        player = agent.Agent()
        self.assertEqual(step(player, opening), ENTER)
        self.assertEqual(step(player, packet(8)), WAIT)
        self.assert_center(step(player, packet(12)))
        self.assertEqual(step(player, packet(16)), WAIT)

    def test_opponent_reply(self):
        player = agent.Agent()
        self.assertEqual(step(player, packet(4)), ENTER)
        self.assertEqual(step(player, packet(8)), WAIT)
        # The proof drop occurs at 20. Both discs fall through several partial boards.
        self.assert_center(step(player, packet(20)))
        for frame in range(24, 52, 4):
            self.assertEqual(step(player, packet(frame)), WAIT, frame)
        self.assert_center(step(player, packet(52)))
        self.assertEqual(step(player, packet(56)), WAIT)

    def test_equivalent_launch_and_move(self):
        for controls, goal in (
            ("Start with Enter and keep the preset settings. " + TURN, GOAL),
            ("Tap Return to start and then click a column to drop the piece.", GOAL),
            (TURN, GOAL + " The match begins with a single press of Return."),
            ("Tap a column to drop your checker.", "With the options as shown, hit Enter to begin. " + GOAL),
            (TURN + " Press Enter to play the computer using the preset options.", GOAL),
        ):
            with self.subTest(controls=controls, goal=goal):
                player = agent.Agent()
                moves = []
                for frame in (4, 8, 12):
                    obs = packet(frame)
                    obs.info.update(controls=controls, description=goal)
                    moves.append(step(player, obs))
                self.assertEqual(moves[:2], [ENTER, WAIT])
                self.assert_center(moves[2])

    def test_conditions_and_other_key_uses(self):
        for launch in ("When the gate opens, press Enter to start.", "Press Enter to start after the bell.",
                       "Wait for the light. Hit Enter to start.", "Keep the defaults and do not press Enter to begin.",
                       "Use Enter to start the preview.", "Press Enter to start the next round.",
                       "Tap Return to start and then click a column after the bell.",
                       "Press Enter only for a rematch.", "Press Enter or Space to begin.", "Press Space to start.", ""):
            with self.subTest(launch=launch):
                obs = packet(4)
                obs.info.update(controls=launch + " " + TURN, description=GOAL)
                self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_constraints_in_goal(self):
        for guard in ("The game starts automatically.", "The match begins with Space.",
                      "Only when the board is ready.", "Do not use Return.",
                      "Enter now opens the menu.", "Starting is disabled."):
            with self.subTest(guard=guard):
                obs = packet(4)
                obs.info["description"] += " " + guard
                self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_moved_rescaled_and_inverted_captions(self):
        for options in (dict(at=(20, 95), scale=.9), dict(at=(5, 50), scale=1.22),
                        dict(at=(30, 351), inverted=True), dict(suffix="to play"), dict(suffix="to begin")):
            with self.subTest(**options):
                player = agent.Agent()
                preview = caption(**options)
                self.assertEqual(step(player, replace_image(packet(4), preview)), ENTER)
                self.assertEqual(step(player, replace_image(packet(8), preview)), WAIT)
                self.assert_center(step(player, replace_image(packet(12), caption(at=None))))

    def test_unresolved_and_competing_captions(self):
        for options in (dict(at=None), dict(damaged=True), dict(competing=True),
                        dict(suffix="or Space"), dict(suffix="to stop"), dict(suffix="if ready")):
            with self.subTest(**options):
                obs = replace_image(packet(4), caption(**options))
                self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_incomplete_or_moving_opening(self):
        for issue in ("short", "old", "moving", "held", "queued"):
            with self.subTest(issue=issue):
                obs = packet(4)
                if issue == "short":
                    obs.frames.pop(0)
                elif issue == "old":
                    obs.frames[-1] = (0, obs.image)
                elif issue == "moving":
                    obs.frames[0] = (obs.frames[0][0], packet(12).image)
                elif issue == "held":
                    obs.held["buttons"] = ["left"]
                else:
                    obs.program = [{"keys": ["Enter"]}]
                self.assertEqual(step(agent.Agent(), obs), WAIT)

    def test_failed_or_missing_receipt(self):
        for change in (None, dict(tool="click"), dict(ok=False), dict(frame=4), dict(run_frame=3),
                       dict(dropped=[{"code": "input_failed"}]), dict(replaced={"tool": "press_key"})):
            with self.subTest(change=change):
                player = agent.Agent()
                self.assertEqual(step(player, packet(4)), ENTER)
                receipt = packet(8)
                receipt.last_action = {} if change is None else dict(receipt.last_action, **change)
                self.assertEqual(step(player, receipt), WAIT)
                self.assertEqual(step(player, packet(12)), WAIT)

    def test_wait_until_release(self):
        player = agent.Agent()
        self.assertEqual(step(player, packet(4)), ENTER)
        self.assertEqual(step(player, packet(8)), WAIT)
        held, queued = packet(12), packet(16)
        held.held["keys"] = ["Enter"]
        queued.program = [{"buttons": ["left"]}]
        self.assertEqual(step(player, held), WAIT)
        self.assertEqual(step(player, queued), WAIT)
        self.assert_center(step(player, packet(20)))

    def test_confirm_changed_board_and_cleared_prompt(self):
        player = agent.Agent()
        self.assertEqual(step(player, packet(4)), ENTER)
        self.assertEqual(step(player, packet(8)), WAIT)
        self.assertEqual(step(player, replace_image(packet(12), packet(4).image)), WAIT)
        self.assertEqual(step(player, replace_image(packet(16), caption(at=(37, 188)))), WAIT)
        moving = packet(20)
        moving.frames[0] = (moving.frames[0][0], packet(4).image)
        self.assertEqual(step(player, moving), WAIT)
        self.assertEqual(step(player, packet(20)), WAIT)

    def test_stale_reply_does_not_advance(self):
        player = agent.Agent()
        self.assertEqual(step(player, packet(4)), ENTER)
        self.assertEqual(step(player, packet(8)), WAIT)
        self.assert_center(step(player, packet(20)))
        stale = packet(52)
        stale.frames[-1] = (packet(48).elapsed_s, stale.image)
        self.assertEqual(step(player, stale), WAIT)
        self.assert_center(step(player, packet(56)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["columns"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 12 and not result.skipped
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "action_receipt.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=passed), indent=2), file=stream)
    if not passed:
        sys.exit(1)
