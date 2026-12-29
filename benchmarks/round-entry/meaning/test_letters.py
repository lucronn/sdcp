"""Check fixed-pitch caption recognition through the notebook's visual reader."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


def printed(text, size=22, advance=16, inverse=False):
    ink, paper = ("#182c46", "#fcfaec") if inverse else ("#fcfaec", "#182c46")
    image = Image.new("RGB", (640, 400), paper)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=size)
    x = 320 - (len(text) - 1) * advance // 2
    for i, letter in enumerate(text):
        draw.text((x + i * advance, 200), letter, font=font, anchor="mm", fill=ink)
    data = BytesIO()
    image.save(data, "JPEG", quality=93)
    return data.getvalue()


class LetterTests(unittest.TestCase):
    def check_caption(self, text, expected=None, **style):
        jpeg = printed(text, **style)
        with self.subTest(text=text, **style):
            accepted = [key for key in ("Space", "Enter") if key_prompt(jpeg, key)]
            self.assertEqual(accepted, [expected] if expected else [])

    def test_mixed_case_key(self):
        for key in ("Space", "Enter"):
            self.check_caption(key, key)

    def test_fixed_pitch_instruction(self):
        for key in ("Space", "Enter"):
            self.check_caption(f"Press {key.upper()} to start", key)

    def test_dark_ink(self):
        for key in ("Space", "Enter"):
            self.check_caption(key.upper(), key, inverse=True)

    def test_competing_labels(self):
        for text in ("Space or Enter", "Press SPACE  ENTER"):
            self.check_caption(text)

    def test_status_words(self):
        for text in ("Timer", "SCORE", "Speed", "Stage"):
            self.check_caption(text)
            self.check_caption(text, size=16, advance=12, inverse=True)


if __name__ == "__main__":
    modules, kit, output = (Path(p).resolve() for p in sys.argv[1:])
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(modules), str(kit)]
    from agent import key_prompt

    result = unittest.main(argv=["letters"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 5 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((modules / "agent.py").read_bytes()).hexdigest()}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
