"""Check small hollow hints and the first capture on recorded disc boards."""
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


class DiscHints(unittest.TestCase):
    def test_small_rings(self):
        opening = packet("trial", 12)
        for width in (480, 512, 640):
            with self.subTest(width=width):
                reading = read_board(agent.game_thumbnail(opening.image, width))
                self.assertIsNotNone(reading)
                self.assertEqual(reading[0], (OTHER_DIAGONAL, DIAGONAL))

    def test_first_capture_after_release(self):
        player = agent.Agent()
        start, held, move = [player.step(packet("trial", f), tools(640, 400)) for f in (4, 8, 12)]
        self.assertEqual((start.tool, start.params), ("press_key", {"key": "Space"}))
        self.assertEqual(held.tool, "skip")
        self.assertEqual(move.tool, "click")
        x, y = move.params["x"], move.params["y"]
        self.assertTrue(any(abs(x - u) <= 2 and abs(y - v) <= 2
                            for u, v in ((427, 153), (385, 195), (511, 237), (469, 279))))

    def test_still_waiting_for_reply(self):
        player = DiscPlayer("black")
        before, held, placed, reply = [packet("proof", f) for f in (16, 20, 24, 36)]
        self.assertEqual(before.image, held.image)
        self.assertEqual(player.decide(before, agent.game_thumbnail)[0], "click")
        self.assertEqual(player.decide(held, agent.game_thumbnail)[0], "skip")
        self.assertEqual(player.decide(placed, agent.game_thumbnail)[0], "skip")
        self.assertEqual(player.reading[0], place(OTHER_DIAGONAL, DIAGONAL, 1 << 19))
        self.assertEqual(player.decide(reply, agent.game_thumbnail)[0], "click")

    def test_extra_ring(self):
        image = agent.game_thumbnail(packet("trial", 12).image, 512)
        image.paste(image.crop((333, 114, 350, 131)), (265, 80))
        self.assertIsNone(read_board(image))

    def test_missing_broken_or_filled_ring(self):
        opening = agent.game_thumbnail(packet("trial", 12).image, 512)
        surface = opening.getpixel((331, 111))
        for box, color in (((333, 114, 350, 131), surface), ((333, 114, 342, 131), surface),
                           ((340, 121, 344, 125), (10, 10, 10))):
            with self.subTest(box=box):
                image = opening.copy()
                image.paste(color, box)
                self.assertIsNone(read_board(image))

    def test_two_plausible_boards(self):
        opening = agent.game_thumbnail(packet("trial", 12).image, 512)
        image = Image.new("RGB", (2 * opening.width, opening.height))
        image.paste(opening)
        image.paste(opening, (opening.width, 0))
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
    from disc_board import DIAGONAL, OTHER_DIAGONAL, DiscPlayer, place, read_board
    from gga.protocol import Observation, tools
    from PIL import Image

    result = unittest.main(argv=["disc"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 6 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "disc_board.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
