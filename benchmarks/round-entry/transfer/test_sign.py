"""Check printed keyboard commands against same-line verbs, HUD labels and other keys."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


def caption(text, size=28, *, inverse=False, bold=False, stretch=1):
    ink, paper = "#f6edd4", "#152e4e"
    if inverse:
        ink, paper = paper, ink
    strip = Image.new("RGB", (560, 84), paper)
    ImageDraw.Draw(strip).text((280, 42), text, fill=ink, font=ImageFont.load_default(size=size),
                               anchor="mm", stroke_width=int(bold))
    if stretch != 1:
        strip = strip.resize((round(strip.width * stretch), strip.height), Image.Resampling.BILINEAR)
    image = Image.new("RGB", (640, 400), paper)
    image.paste(strip, ((640 - strip.width) // 2, 158))
    stream = BytesIO()
    image.save(stream, "JPEG", quality=93)
    return stream.getvalue()


def first_reply(jpeg, key):
    obs = Observation(
        frame=4, elapsed_s=.2, image=jpeg,
        frames=[(i / 20, jpeg) for i in range(1, 5)],
        info=dict(width=640, height=400, fps=20, grid_frames=4, remaining_s=29.8,
                  controls=f"Tap {key} to get started. Left click to shoot.",
                  description="Hit the red targets. Avoid green targets."),
    )
    action = Agent().step(obs, tools(640, 400))
    return action.tool, validate(action.tool, action.params, 640, 400)


class KeySigns(unittest.TestCase):
    def check_sign(self, text, expected=None, **options):
        jpeg = caption(text, **options)
        for key in ("Space", "Enter"):
            with self.subTest(text=text, key=key, options=options):
                wanted = ("press_key", {"key": key}) if expected == key else ("skip", {})
                self.assertEqual(first_reply(jpeg, key), wanted)

    def test_small_caption(self):
        self.check_sign("Press ENTER to start", "Enter", size=20)
        self.check_sign("Press SPACE to start", "Space", size=16)

    def test_wide_dark_letters(self):
        self.check_sign("Press ENTER to start", "Enter", inverse=True, stretch=1.15)

    def test_large_separated_letters(self):
        self.check_sign("PRESS SPACE TO START", "Space", size=36)
        self.check_sign("Press ENTER to start", "Enter", size=36)

    def test_bold_verb_before_key(self):
        self.check_sign("Press SPACE to start", "Space", bold=True, size=21)

    def test_verb_and_status_without_key(self):
        for text in ("Press", "STAGE", "Speed"):
            self.check_sign(text, bold=True, size=16)

    def test_individual_letters_in_unfamiliar_spacing(self):
        self.check_sign("Space", "Space", size=24)
        self.check_sign("Enter", "Enter", size=32)

    def test_choice_even_if_second_control_is_unreadable(self):
        for text in ("Space or ???", "ENTER or RETURN", "Press Space or Esc", "Tap Enter or click"):
            self.check_sign(text)

    def test_competing_keys_on_one_line(self):
        for text in ("SPACE or ENTER", "Press ENTER or SPACE", "Press Space or Enter"):
            for size in (16, 28, 36):
                self.check_sign(text, size=size)


if __name__ == "__main__":
    modules, kit, output = (Path(p).resolve() for p in sys.argv[1:])
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        raise SystemExit("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["sign"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    pins = {"agent.py": sha256((modules / "agent.py").read_bytes()).hexdigest()}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
