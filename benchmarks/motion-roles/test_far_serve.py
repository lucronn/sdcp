"""Exercise stationary serves at the far end of an oriented JPEG court."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import unittest

from PIL import Image, ImageDraw


def recorded_opening():
    here = Path(__file__).resolve().parent
    archive = Path("motion-binding/transfer/cameras/north.tar.xz")
    benchmarks = here.parent
    if not (benchmarks / archive).is_file():
        benchmarks = here.parents[2] / "sdcp-progress" / "benchmarks"
    folder = "pairs/north-trial"
    with tarfile.open(benchmarks / archive) as source:
        picture = json.load(source.extractfile(f"{folder}/pictures.json"))[0]
        request = json.loads(source.extractfile(f"{folder}/camera-requests.jsonl").readline())
        frames = []
        for stamp, digest in picture["recent"]:
            jpeg = source.extractfile(f"{folder}/pictures/{digest}.jpg").read()
            if sha256(jpeg).hexdigest() != digest:
                raise ValueError("Camera image mismatch")
            frames.append((stamp, jpeg))
    if picture["frame"] != request["frame"] or picture["image"] != picture["recent"][-1][1]:
        raise ValueError("Camera frame mismatch")
    return Observation(frame=picture["frame"], elapsed_s=picture["seconds"], frames=frames,
                       image=frames[-1][1], held=picture["held"], **request["fields"])


def court(side="bottom", *, balls=(.31,), depth=.11, mark="disc", rail_start=.02, offset=0):
    vertical = side in ("left", "right")
    width, height = (250, 400) if vertical else (400, 250)
    image = Image.new("RGB", (width, height), "#102340")
    draw = ImageDraw.Draw(image)
    for x in (22, width - 26):
        draw.rectangle((x, round(height * rail_start), x + 3, height - 4), "#7394b1")
    draw.rectangle((round(.40 * width), height - 24, round(.60 * width), height - 16), "#55ebd2")
    for position in balls:
        x, y = round(position * width), round(depth * height) + offset
        box = x - 6, y - 6, x + 6, y + 6
        if mark == "square":
            draw.rectangle(box, "#ffaa40")
        elif mark == "ring":
            draw.ellipse(box, outline="#ffaa40", width=3)
        else:
            draw.ellipse(box, "#ffaa40")
        if mark == "legend":
            draw.rectangle((x + 10, y - 6, x + 12, y + 6), "white")
        if mark == "second":
            draw.ellipse((x - 6, height // 2 - 6, x + 6, height // 2 + 6), "#ffaa40")
    if side in ("left", "top"):
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if vertical:
        image = image.transpose(Image.Transpose.TRANSPOSE)
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def packet(side="bottom", *, controls=None, frame=4, step=0, **scene):
    if controls is None:
        pair = "Up or Down" if side in ("left", "right") else "Left or Right"
        controls = f"Hold {pair} to slide the paddle. Your first move starts play."
    frames = [(i / 20, court(side, offset=step * (i - frame), **scene)) for i in range(frame - 3, frame + 1)]
    info = dict(width=400, height=250, controls=controls, description="Block the ball with your paddle.",
                fps=20, grid_frames=4)
    return Observation(frame=frame, elapsed_s=frame / 20, info=info, image=frames[-1][1],
                       frames=frames, held={}, last_action={}, program=[], program_left_s=0)


def play(obs, player=None):
    size = obs.info["width"], obs.info["height"]
    action = (player or Agent()).step(obs, tools(*size))
    validate(action.tool, action.params, *size)
    return action.tool, action.params


class FarServe(unittest.TestCase):
    def assert_stroke(self, action, key):
        tool, params = action
        self.assertEqual(tool, "hold_keys")
        self.assertEqual(params["keys"], [key])
        self.assertIn(params["duration_ms"], (50, 100, 150))

    def test_recorded_first_packet(self):
        self.assert_stroke(play(recorded_opening()), "ArrowUp")

    def test_paddle_orientation_and_offset(self):
        for side in ("left", "right", "top", "bottom"):
            keys = ("ArrowUp", "ArrowDown") if side in ("left", "right") else ("ArrowLeft", "ArrowRight")
            for position, depth, key in zip((.31, .69), (.09, .14), keys):
                with self.subTest(side=side, key=key):
                    self.assert_stroke(play(packet(side, balls=(position,), depth=depth)), key)

    def test_ordinary_launch_wording(self):
        for controls in ("Left or Right keys to steer the paddle. Tap either to serve.",
                         "Use Left and Right to guide the paddle. Your first input sets the ball in motion.",
                         "Control your paddle with Right / Left. The first key press starts the rally."):
            with self.subTest(controls=controls):
                self.assert_stroke(play(packet(controls=controls)), "ArrowLeft")

    def test_unlinked_or_unsupported_launch(self):
        for clause in ("", "A buzzer sets the ball in motion.", "The ball starts moving by itself.",
                       "Move after play starts.", "Move to serve if the light turns green.",
                       "Press Shift to launch and move.", "Move to serve. Space serves too."):
            with self.subTest(clause=clause):
                self.assertEqual(play(packet(controls="Hold Left or Right to slide. " + clause)), ("skip", {}))

    def test_hud_and_shape_rejections(self):
        for scene in (dict(rail_start=.20), dict(balls=(.03,)), dict(mark="square"),
                      dict(mark="ring"), dict(mark="legend"), dict(depth=.02), dict(balls=())):
            with self.subTest(scene=scene):
                self.assertEqual(play(packet(**scene)), ("skip", {}))

    def test_ambiguity_and_external_lamp(self):
        self.assertEqual(play(packet(balls=(.31, .69))), ("skip", {}))
        self.assertEqual(play(packet(mark="second")), ("skip", {}))
        self.assert_stroke(play(packet(balls=(.03, .69))), "ArrowRight")
        obs = packet()
        obs.frames[0] = (.05, court(balls=(.69,)))
        self.assertEqual(play(obs), ("skip", {}))

    def test_missing_pictures_or_busy_controls(self):
        obs = packet()
        obs.frames.pop(0)
        self.assertEqual(play(obs), ("skip", {}))
        for state in (dict(program_left_s=.15), dict(held={"keys": ["ArrowLeft"]}),
                      dict(last_action={"frame": 4, "ok": True, "replaced": True})):
            obs = packet()
            for key, value in state.items():
                setattr(obs, key, value)
            with self.subTest(state=state):
                self.assertEqual(play(obs), ("skip", {}))

    def test_wait_for_motion_then_follow_the_ball(self):
        player = Agent()
        self.assert_stroke(play(packet(), player), "ArrowLeft")
        self.assertEqual(play(packet(frame=8), player), ("skip", {}))
        self.assertEqual(play(packet(frame=12), player), ("skip", {}))
        moving = packet(frame=16, balls=(.69,), depth=.46, step=4)
        self.assert_stroke(play(moving, player), "ArrowRight")
        self.assert_stroke(play(packet(frame=20), player), "ArrowLeft")


if __name__ == "__main__":
    sys.path[:0] = [str(Path(value).resolve()) for value in sys.argv[1:3]]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    unittest.main(argv=sys.argv[:1], verbosity=2)
