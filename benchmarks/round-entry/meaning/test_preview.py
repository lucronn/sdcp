"""Check a photographed start on a board that can already be read."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


PLAY = "Click a square to place a black disc and flip the white discs between yours."
GOAL = "You play black against the computer. Finish with more discs than your opponent."
SKIP = ("skip", {})


def picture(label, clock="", marker=False, hints=(), radius=6):
    image = Image.new("RGB", (640, 400), "#303030")
    draw = ImageDraw.Draw(image)
    for row in range(8):
        for col in range(8):
            x, y = 288 + 40 * col, 40 + 40 * row
            draw.rectangle((x, y, x + 38, y + 38), "#36865e")
            if row in (3, 4) and col in (3, 4):
                draw.circle((x + 20, y + 20), 14, "white" if row == col else "black")
            if (row, col) in hints:
                draw.circle((x + 20, y + 20), radius, "#f4c05c")
    font = ImageFont.load_default(size=24)
    draw.text((136, 200), label, font=font, fill="white", anchor="mm")
    draw.text((136, 18), clock, font=font, fill="white", anchor="mm")
    if marker:
        draw.circle((130, 130), 15, "orange")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=93)
    return buf.getvalue()


def request(frame=4, label="Space to play", key="Space", **picture_args):
    jpeg = picture(label, **picture_args)
    info = dict(controls=f"Press {key} to start. " + PLAY, description=GOAL,
                width=640, height=400, fps=20, grid_frames=4, remaining_s=30 - frame / 20)
    receipt = dict(tool="press_key", ok=True, run_frame=5, received_frame=6, frame=8)
    return Observation(image=jpeg, frame=frame, elapsed_s=frame / 20, info=info,
                       frames=[(i / 20, jpeg) for i in range(frame - 3, frame + 1)],
                       last_action=receipt if frame == 8 else {})


class BoardPreview(unittest.TestCase):
    def setUp(self):
        self.player = Agent()

    def step(self, packet):
        action = self.player.step(packet, tools(640, 400))
        validate(action.tool, action.params, 640, 400)
        return action.tool, action.params

    def test_preview_and_delayed_play(self):
        self.assertEqual(self.step(request()), ("press_key", {"key": "Space"}))
        self.assertEqual(self.step(request(8)), SKIP)
        self.assertEqual(self.step(request(12, clock="0:29")), SKIP)
        self.assertEqual(self.step(request(16, marker=True)), SKIP)
        self.assertEqual(self.step(request(20, "Your turn"))[0], "click")
        self.assertEqual(self.step(request(24, "Your turn")), SKIP)

    def test_immediate_play_after_release(self):
        self.assertEqual(self.step(request(4, "Enter to start", "Enter")), ("press_key", {"key": "Enter"}))
        self.assertEqual(self.step(request(8, "Your turn", "Enter"))[0], "click")

    def test_already_playing(self):
        self.assertEqual(self.step(request(4, "Your turn"))[0], "click")

    def test_missing_receipt(self):
        self.assertEqual(self.step(request()), ("press_key", {"key": "Space"}))
        packet = request(8, "Your turn")
        packet.last_action = {}
        self.assertEqual(self.step(packet), SKIP)
        self.assertEqual(self.step(request(12, "Your turn")), SKIP)

    def test_wait_for_release(self):
        self.assertEqual(self.step(request()), ("press_key", {"key": "Space"}))
        packet = request(8, "Your turn")
        packet.held = {"keys": ["Space"]}
        self.assertEqual(self.step(packet), SKIP)
        self.assertEqual(self.step(request(12, "Your turn"))[0], "click")

    def test_moving_board(self):
        packet = request()
        packet.frames[0] = (.05, picture("Space to play", marker=True))
        self.assertNotEqual(self.step(packet)[0], "press_key")

    def test_marked_legal_moves_after_start(self):
        options = ((2, 3), (3, 2), (4, 5), (5, 4))
        self.assertEqual(self.step(request()), ("press_key", {"key": "Space"}))
        tool, point = self.step(request(8, "Your turn", hints=options))
        self.assertEqual(tool, "click")
        self.assertIn(((point["y"] - 40) // 40, (point["x"] - 288) // 40), options)

    def test_unexplained_marks_block_play(self):
        for hints, radius in [(((1, 1),), 6), (((2, 3), (2, 4)), 6), (((2, 3),), 13)]:
            with self.subTest(hints=hints, radius=radius):
                self.setUp()
                self.assertEqual(self.step(request()), ("press_key", {"key": "Space"}))
                self.assertEqual(self.step(request(8, "Your turn", hints=hints, radius=radius)), SKIP)


if __name__ == "__main__":
    modules, kit, output = (Path(p).resolve() for p in sys.argv[1:])
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        sys.exit("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["preview"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
        sys.exit(1)
    hashes = {name: sha256((modules / name).read_bytes()).hexdigest()
              for name in ("agent.py", "disc_board.py")}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=hashes, tests=result.testsRun, passed=True), indent=2), file=stream)
