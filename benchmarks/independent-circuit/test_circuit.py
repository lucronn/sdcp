"""Check the lamp reader and deliberately damage copies of a real control."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
from shutil import copytree
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw


grade = run_path(str(Path(__file__).with_name("grade.py")))


def picture(states):
    frame = Image.new("RGB", (640, 400), "#121923")
    pen = ImageDraw.Draw(frame)
    for index, fill in enumerate(states):
        x = 208 + index * 32
        pen.ellipse((x - 9, 7, x + 9, 25), fill=fill)
    out = BytesIO()
    frame.save(out, "JPEG", quality=65)
    return out.getvalue()


class CircuitChecks(unittest.TestCase):
    def test_all_nine_scores(self):
        for count in range(9):
            data = picture(["white"] * count + ["#41474e"] * (8 - count))
            self.assertEqual(grade["lamps"](data), count)

    def test_never_guess_a_score(self):
        for states in (["#41474e", "white"] + ["#41474e"] * 6,
                       ["#41474e"] * 7 + ["#999999"], ["black"] * 8):
            with self.assertRaises(ValueError):
                grade["lamps"](picture(states))

    def test_corrupt_control(self):
        case = grade["driver"]["case_for"]("carry")
        with TemporaryDirectory() as temp:
            root = copytree(args.lab / "pairs/carry-proof", Path(temp) / "test")

            def check():
                return grade["measure"](root, case, case["proof_book"], case["proof_agent"], tools, proof=True)

            self.assertGreater(check()[0]["score"], 0)
            ledger = root / "turns.jsonl"
            original = ledger.read_bytes()
            rows = [json.loads(line) for line in original.splitlines()]
            for key, value in (("relay_ms", 200), ("previous", {}), ("frame", 15)):
                lines = rows.copy()
                lines[2] = dict(lines[2], **{key: value})
                ledger.write_text("".join(json.dumps(row) + "\n" for row in lines))
                with self.assertRaises((AssertionError, ValueError), msg=key):
                    check()
            ledger.write_bytes(original)
            image = root / "pictures" / (rows[0]["image_sha256"] + ".jpg")
            image.write_bytes(b"corrupted")
            with self.assertRaisesRegex(ValueError, "Picture differs"):
                check()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("lab", "benchmarks", "kit"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    tools = grade["readers"](args.benchmarks, args.kit)
    unittest.main(argv=["test_circuit"])
