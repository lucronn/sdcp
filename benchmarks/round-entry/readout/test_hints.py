"""Check side assignments and hollow move indicators against captured board pictures."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest


def packet(role, number):
    root = args.lab / "pairs" / ("discs-" + role)
    index = number // 4 - 1
    pic = json.loads((root / "pictures.json").read_bytes())[index]
    row = json.loads((root / "camera-requests.jsonl").read_text().splitlines()[index])
    assert row["frame"] == pic["frame"] == number and not row["history"]

    def jpeg(digest):
        data = (root / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == digest
        return data

    images = [(t, jpeg(key)) for t, key in pic["recent"]]
    return Observation(frame=number, image=jpeg(pic["image"]), frames=images, held=pic["held"],
                       elapsed_s=pic["seconds"], **row["fields"])


class Hints(unittest.TestCase):
    def test_explicit_assignment(self):
        info = packet("trial", 4).info
        rules, goal = info["controls"], info["description"]
        self.assertEqual(disc_side(rules, goal), "black")
        swapped = goal.replace("black first against the white", "white against the black")
        self.assertEqual(disc_side(rules, swapped), "white")

    def test_conflicts(self):
        info = packet("trial", 4).info
        rules, goal = info["controls"], info["description"]
        for other in (goal.replace("white computer", "black computer"), goal + " You are white.",
                      goal + " Never play black.", goal.replace("Play black first", "Choose a side")):
            self.assertIsNone(disc_side(rules, other))
        self.assertIsNone(disc_side(rules.replace("your disc", "a white disc"), goal))

    def test_board_geometry(self):
        start = packet("trial", 12)
        for width, box in ((512, (35, 45, 255, 255)), (640, (44, 56, 319, 319))):
            picture = agent.game_thumbnail(start.image, width)
            self.assertEqual(read_board(picture), ((OTHER_DIAGONAL, DIAGONAL), box))

    def test_first_move_after_launch(self):
        player = agent.Agent()
        actions = [player.step(packet("trial", f), tools(640, 400)) for f in (4, 8, 12)]
        self.assertEqual((actions[0].tool, actions[0].params), ("press_key", {"key": "Space"}))
        self.assertEqual(actions[1].tool, "skip")
        self.assertEqual(actions[2].tool, "click")
        x, y = actions[2].params["x"], actions[2].params["y"]
        self.assertTrue(any(abs(x - u) <= 2 and abs(y - v) <= 2
                            for u, v in ((184, 156), (144, 196), (264, 236), (224, 276))))

    def test_marks_after_reply(self):
        placed = place(OTHER_DIAGONAL, DIAGONAL, 1 << 19)
        before = read_board(agent.game_thumbnail(packet("proof", 24).image, 512))
        self.assertIsNotNone(before)
        self.assertEqual(before[0], placed)
        after = read_board(agent.game_thumbnail(packet("proof", 36).image, 512))
        self.assertIsNotNone(after)
        self.assertTrue(our_turn_after(*placed, after[0]))
        self.assertEqual(before[1], after[1])

    def test_illegal_ring(self):
        image = agent.game_thumbnail(packet("trial", 12).image, 640).copy()
        marker = image.crop((173, 145, 195, 167))
        image.paste(marker, (93, 105))
        self.assertIsNone(read_board(image))

    def test_incomplete_or_broken_ring(self):
        for box in ((173, 145, 195, 167), (173, 145, 184, 167), (181, 153, 187, 159)):
            image = agent.game_thumbnail(packet("trial", 12).image, 640).copy()
            fill = image.getpixel((105, 115)) if box[0] == 173 else (15, 15, 15)
            image.paste(fill, box)
            self.assertIsNone(read_board(image))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "lab", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from disc_board import DIAGONAL, OTHER_DIAGONAL, disc_side, our_turn_after, place, read_board
    from gga.protocol import Observation, tools

    result = unittest.main(argv=["hints"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 7 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "disc_board.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
