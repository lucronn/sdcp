"""Exercise board starts, later actions and competing headings on the SDK camera."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


WAIT = "skip", {}
ENTER = "press_key", {"key": "Enter"}
SURVEY = "Reveal safe squares. Each number counts the mines in neighboring squares."
REVEAL = "Left-click a covered square to reveal it."


def opening(family, count=1, role="proof"):
    folder = args.lab / "pairs" / f"{family}-{role}"

    def photo(key):
        jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == key
        return jpeg

    records = json.loads((folder / "pictures.json").read_text())
    with (folder / "camera-requests.jsonl").open() as stream:
        for i in range(count):
            request = json.loads(next(stream))
            record = records[i]
            assert request["frame"] == record["frame"] == 4 * (i + 1) and not request["history"]
            frames = [(t, photo(key)) for t, key in record["recent"]]
            yield Observation(image=photo(record["image"]), elapsed_s=record["seconds"], frames=frames,
                              held=record["held"], frame=record["frame"], **request["fields"])


def step(player, obs):
    size = obs.info["width"], obs.info["height"]
    reply = player.step(obs, tools(*size))
    return reply.tool, validate(reply.tool, reply.params, *size)


def field_reply(later, intro="Press Enter to begin. "):
    obs = next(opening("field"))
    obs.info.update(controls=f"{intro}{REVEAL} {later}", description=SURVEY)
    return step(Agent(), obs)


def caption(second, size):
    image = Image.new("RGB", (640, 400), "#182b43")
    draw = ImageDraw.Draw(image)
    draw.text((190, 196), "Press Enter", font=ImageFont.load_default(size=32), fill="white", anchor="mm")
    draw.text((500, 90), second, font=ImageFont.load_default(size=size), fill="white", anchor="mm")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=93)
    return buf.getvalue()


class BoardScope(unittest.TestCase):
    def test_opening_picture_and_first_play(self):
        for family, key, turns in (("columns", "Enter", 3), ("field", "Enter", 4), ("discs", "Space", 3)):
            with self.subTest(family=family):
                first = next(opening(family, role="trial"))
                self.assertEqual(step(Agent(), first), ("press_key", {"key": key}))
                player = Agent()
                actions = [step(player, packet) for packet in opening(family, turns)]
                self.assertEqual(actions[0], ("press_key", {"key": key}))
                self.assertEqual(actions[1:-1], [WAIT] * (turns - 2))
                self.assertEqual(actions[-1][0], "click")

    def test_opponent_move_is_part_of_gameplay(self):
        drop = "Press Enter to start. Click a column to drop a disc into the lowest open row, then "
        for tail, expected in (("wait for the opponent’s yellow disc to settle.", ENTER),
                               ("wait for the computer to play.", ENTER),
                               ("wait for the computer to signal.", WAIT),
                               ("wait for the bell.", WAIT),
                               ("wait for the computer's blue disc to land. Wait until ready.", WAIT)):
            with self.subTest(tail=tail):
                obs = next(opening("columns"))
                obs.info["controls"] = drop + tail
                self.assertEqual(step(Agent(), obs), expected)

    def test_opening_guards_survive_a_later_move(self):
        for guard in ("Wait for the bell.", "Wait for the computer's blue disc to land.",
                      "Press Space to play.", "Do not start yet."):
            with self.subTest(guard=guard):
                obs = next(opening("columns"))
                obs.info["controls"] = guard + " " + obs.info["controls"]
                self.assertEqual(step(Agent(), obs), WAIT)

    def test_later_round_requires_a_result_and_an_independent_start(self):
        for later in ("Click New field after a win to play again.",
                      "After a loss, tap the new board button to play again."):
            with self.subTest(later=later):
                self.assertEqual(field_reply(later), ENTER)
                self.assertEqual(field_reply(later, intro=""), WAIT)

    def test_ambiguous_or_qualified_restart(self):
        for later in ("Click New field to play again.",
                      "Click New field after a win or a signal to play again.",
                      "Click New field after a loss to play again. Wait for the horn.",
                      "Click New field after a win to play again. Hit Space to begin.",
                      "Click New field after a loss to play again. Click New game after a win to play again."):
            with self.subTest(later=later):
                self.assertEqual(field_reply(later), WAIT)

    def test_small_heading_and_competing_key(self):
        first = next(opening("field"))
        self.assertTrue(key_prompt(first.image, "Enter"))
        self.assertFalse(key_prompt(first.image, "Space"))
        for size in (16, 24, 32):
            for text in ("SQUARES", "POINTS", "STAGE", "Space", "SPACE"):
                with self.subTest(size=size, text=text):
                    jpeg = caption(text, size)
                    self.assertEqual(key_prompt(jpeg, "Enter"), text.lower() != "space")
                    self.assertFalse(key_prompt(jpeg, "Space"))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from agent import Agent, key_prompt
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["board_scope"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 6 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py", "disc_board.py", "minefield.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
