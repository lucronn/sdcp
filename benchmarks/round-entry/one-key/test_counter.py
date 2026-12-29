"""Check the referee separately from every participant."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import counter
import panel
from regrade import Judge


def render(left, right):
    """Exercise alignment, JPEG compression and number boundaries in a test picture."""
    plane = Image.new("RGB", (100, 100), "#eeeeee")
    text = left.ljust(16 - len(right)) + right
    assert len(text) == 16
    for col, letter in enumerate(text):
        for i, value in enumerate(digits[letter]):
            if value:
                plane.putpixel((6 * col + i % 6, i // 6), (97, 97, 97))
    canvas = Image.new("RGB", (640, 400))
    canvas.paste(plane.resize((380, 380), Image.Resampling.NEAREST), (130, 10))
    stream = BytesIO()
    canvas.save(stream, format="JPEG", quality=82)
    return stream.getvalue()


class CounterTests(TestCase):
    def test_numbers(self):
        for number in [*range(10), -1, 105, 4068, 92475]:
            with self.subTest(n=number):
                self.assertEqual(judge.read_score(render(str(number), "HI 56")), (number, 56))

    def test_obstructed_or_invalid(self):
        self.assertEqual(judge.read_score(render("H7", "HI 20")), (None, 20))
        for word in ("1?", "?1", "0123", "I56", "9?5", "1? 7", "- "):
            self.assertEqual(counter.counters(word + "   HI ?1"), (None, None))
        with self.assertRaises(OSError):
            judge.read_score(b"invalid")
        damaged = BytesIO()
        Image.new("RGB", (640, 24)).save(damaged, "JPEG")
        with self.assertRaises(ValueError):
            judge.read_score(damaged.getvalue())

    def test_temporal(self):
        readings = [(0, 0)] * 4 + [(7, 0), (None, 0), (7, 0), (3, 0), (3, 0)]
        score = counter.best(readings)
        self.assertEqual((score["points"], score["frame"], score["unconfirmed_peak"]), (3, 9, 7))
        score = counter.best(readings + [(None, 7), (0, 7)])
        self.assertEqual((score["points"], score["frame"], score["source"]), (7, 11, "high"))
        for opening in ([(None, 0)] * 4, [(0, None), (None, 0)] * 2, [(0, 5)] * 4):
            with self.assertRaises(ValueError):
                counter.best(opening + [(1, 1)] * 5)
        with self.assertRaises(ValueError):
            counter.best([(0, 0)] * 4 + [(None, 0)] * 16)

    def test_idle_and_corrupt_recording(self):
        case = panel.case("tappump", cases["tappump"], 10)
        player = judge.identity(book)
        folder = args.idle
        card, views, actions = judge.measure(folder, case, "idle", player)
        self.assertEqual((card["scores"]["10"]["points"], len(views), len(set(views))), (0, 196, 1))
        self.assertEqual(actions, [["skip", {}]] * 49)
        with TemporaryDirectory() as temp:
            scratch = Path(temp)
            for name in judge.board["FILES"]:
                copyfile(folder / name, scratch / name)
            (scratch / "pictures").mkdir()
            jpeg = Path("pictures") / (views[0] + ".jpg")
            original = (folder / jpeg).read_bytes()
            self.assertEqual(sha256(original).hexdigest(), views[0])
            (scratch / jpeg).write_bytes(original[:-1])
            with self.assertRaisesRegex(ValueError, "Picture differs"):
                judge.measure(scratch, case, "idle", player)
            (scratch / jpeg).write_bytes(original)
            turns = scratch / "turns.jsonl"
            rows = turns.read_bytes().splitlines()
            second = json.loads(rows[1])
            second["previous"]["ok"] = False
            rows[1] = json.dumps(second).encode()
            turns.write_bytes(b"\n".join(rows) + b"\n")
            with self.assertRaisesRegex(ValueError, "receipt differs"):
                judge.measure(scratch, case, "idle", player)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "cache", "idle"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    judge = Judge(args.benchmarks, args.kit, args.cache)
    cases, _ = panel.inventory(args.cache)
    digits = {letter: glyph for glyph, letter in counter.templates(args.cache / "bundle.js").items()}
    with TemporaryDirectory() as work:
        book = Path(work) / "idle.ipynb"
        book.write_bytes(panel.control_book("idle"))
        main(argv=[sys.argv[0]], verbosity=2)
