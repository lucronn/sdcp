"""Check paddle controls and motion on the last transfer cameras and new JPEG courts."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import unittest

from PIL import Image, ImageDraw


def recorded(name, stream, count):
    here = Path(__file__).resolve().parent
    archive = Path("motion-evidence/transfer/cameras") / f"{name}.tar.xz"
    benchmarks = here.parent
    if not (benchmarks / archive).is_file():
        benchmarks = here.parents[2] / "sdcp-progress" / "benchmarks"
    folder = f"pairs/{name}-{stream}"
    with tarfile.open(benchmarks / archive) as source:
        pictures = json.load(source.extractfile(f"{folder}/pictures.json"))
        requests = source.extractfile(f"{folder}/camera-requests.jsonl")
        for picture in pictures[:count]:
            request = json.loads(requests.readline())
            frames = []
            for stamp, digest in picture["recent"]:
                jpeg = source.extractfile(f"{folder}/pictures/{digest}.jpg").read()
                if sha256(jpeg).hexdigest() != digest:
                    raise ValueError("Camera image mismatch")
                frames.append((stamp, jpeg))
            if picture["frame"] != request["frame"] or picture["image"] != picture["recent"][-1][1]:
                raise ValueError("Camera frame mismatch")
            yield Observation(frame=picture["frame"], elapsed_s=picture["seconds"], frames=frames,
                              image=frames[-1][1], held=picture["held"], **request["fields"])


def court(side, x, y, *, stripe=None, twin=False, color="#ffbc38", guard="#44d4f8"):
    image = Image.new("RGB", (400, 250), "#1c2537")
    draw = ImageDraw.Draw(image)
    draw.rectangle((163, 222, 236, 230), guard)
    if stripe:
        rectangle, paint = stripe
        draw.rectangle(rectangle, paint)
    for center in ((x, 399 - x) if twin else (x,)):
        draw.ellipse((center - 6, y - 6, center + 6, y + 6), color)
    if side in ("left", "top"):
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if side in ("left", "right"):
        image = image.transpose(Image.Transpose.TRANSPOSE)
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=96, subsampling=0)
    return buffer.getvalue()


CONTROLS = "Hold ArrowLeft or ArrowRight to slide the guard. Either key launches the orb."
GOAL = "Keep the gold orb in play. Every bounce off the blue guard earns one point."
STRIPE = ((284, 204, 305, 206), "#d07c62")


def packet(controls=CONTROLS, goal=GOAL, *, side="bottom", x=115, dy=0, frame=4, **scene):
    frames = [(i / 20, court(side, x, 123 + (i - frame) * dy, **scene))
              for i in range(frame - 3, frame + 1)]
    width, height = (250, 400) if side in ("left", "right") else (400, 250)
    info = dict(width=width, height=height, controls=controls, description=goal, fps=20, grid_frames=4)
    return Observation(frame=frame, elapsed_s=frame / 20, frames=frames, image=frames[-1][1],
                       info=info, held={}, last_action={}, program=[], program_left_s=0)


def play(obs, player=None):
    size = obs.info["width"], obs.info["height"]
    action = (player or Agent()).step(obs, tools(*size))
    validate(action.tool, action.params, *size)
    return action.tool, action.params


class PaddleTracks(unittest.TestCase):
    def assert_stroke(self, action, *keys):
        tool, params = action
        self.assertEqual(tool, "hold_keys")
        self.assertIn(params["keys"], [[key] for key in keys])
        self.assertIn(params["duration_ms"], (50, 100, 150))

    def test_recorded_openings(self):
        for name, keys in (("copper", ("ArrowUp", "ArrowDown")), ("onyx", ("ArrowLeft", "ArrowRight"))):
            with self.subTest(name=name):
                player = Agent()
                first, next_turn = recorded(name, "trial", 2)
                self.assert_stroke(play(first, player), *keys)
                self.assertEqual(play(next_turn, player), ("skip", {}))

    def test_follow_the_return_after_the_recorded_long_press(self):
        # The proof cameras show a single long hold, then two opposite flights.
        for name, turns in (("copper", {44: "ArrowUp", 76: "ArrowDown"}),
                            ("onyx", {48: "ArrowLeft", 112: "ArrowRight"})):
            with self.subTest(name=name):
                player = Agent()
                actions = {obs.frame: play(obs, player) for obs in recorded(name, "proof", max(turns) // 4)}
                for frame in (8, 12, 16):
                    self.assertEqual(actions[frame], ("skip", {}))
                for frame, key in turns.items():
                    self.assert_stroke(actions[frame], key)

    def test_quantities_and_opposite_walls(self):
        for side, opposite, pair, key in (("left", "right", "↑ / ↓", "ArrowUp"),
                                         ("right", "left", "Down or Up", "ArrowUp"),
                                         ("bottom", "top", "Arrow Left or Arrow Right", "ArrowLeft"),
                                         ("top", "bottom", "Right / Left", "ArrowLeft")):
            for quantity in ("twice", "nine times", "13 times in a row"):
                with self.subTest(side=side, quantity=quantity):
                    controls = f"Hold {pair} to move your {side} bat. First motion serves the pebble."
                    goal = f"Deflect the amber pebble {quantity}. It rebounds off the wall on the {opposite}."
                    self.assertEqual(paddle_controls(controls, goal)[0], side)
                    self.assert_stroke(play(packet(controls, goal, side=side)), key)

    def test_contact_links_an_unfamiliar_control_name(self):
        for name in ("skiff", "slider", "reflector", "racket"):
            with self.subTest(name=name):
                controls = f"Slide the {name} with Left or Right. Your first key press starts the rally."
                goal = f"Bounce the golden disc off your {name} for points."
                self.assert_stroke(play(packet(controls, goal, x=283)), "ArrowRight")
        self.assertEqual(play(packet("Slide the skiff with Left or Right. Your first move serves.",
                                     "Return the gold disc with your raft.")), ("skip", {}))

    def test_uncolored_object_and_scoring_clauses(self):
        controls = "Use Up or Down to move the left bar. Your first movement starts the rally."
        for goal in ("Bounce the marble back for a point.", "Keep the marble in play. Each return scores.",
                     "Return the marble. A miss costs one point. It bounces off the top and bottom walls."):
            with self.subTest(goal=goal):
                self.assert_stroke(play(packet(controls, goal, side="left")), "ArrowUp")
        self.assert_stroke(play(packet(controls, "Return the white marble.", side="left", color="white")),
                           "ArrowUp")
        for goal in ("Return the white marble.", "Return the gold marble. Each hit costs one point."):
            self.assertEqual(play(packet(controls, goal, side="left")), ("skip", {}))

    def test_letters_and_axis(self):
        for keys, side, expected in (("W or S", "left", "w"), ("D / A", "bottom", "a")):
            with self.subTest(keys=keys):
                controls = f"Hold {keys} to steer the shield. Either key starts play."
                self.assert_stroke(play(packet(controls, "Return the orb with your shield.", side=side)), expected)

    def test_small_dimmer_scenery_and_repeated_flight(self):
        player = Agent()
        self.assert_stroke(play(packet(stripe=STRIPE), player), "ArrowLeft")
        self.assertEqual(play(packet(stripe=STRIPE, frame=8), player), ("skip", {}))
        self.assert_stroke(play(packet(stripe=STRIPE, frame=12, x=299, dy=4), player), "ArrowRight")
        self.assert_stroke(play(packet(stripe=STRIPE, frame=16, x=109, dy=-4), player), "ArrowLeft")

    def test_credible_second_bars_stay_ambiguous(self):
        for stripe in (((280, 204, 350, 212), "#d07c62"), ((40, 218, 110, 226), "#44d4f8"),
                       ((40, 204, 61, 206), "#44d4f8"), ((40, 15, 110, 23), "#d07c62")):
            for dy in (0, 4):
                with self.subTest(stripe=stripe, dy=dy):
                    self.assertEqual(play(packet(stripe=stripe, dy=dy)), ("skip", {}))

    def test_unsupported_serve_and_ball(self):
        for launch in ("", "The orb starts moving on its own.", "Press Space to serve.",
                       "Move after the serve.", "The first move starts play. A click serves.",
                       "Move to serve when the moon rises.", "The first move serves the red stone."):
            with self.subTest(launch=launch):
                self.assertEqual(play(packet("Hold Left or Right to slide the guard. " + launch)), ("skip", {}))
        for dy in (0, 5):
            for scene in (dict(twin=True), dict(color="#34c3ff"), dict(guard="#f24446")):
                with self.subTest(scene=scene, dy=dy):
                    self.assertEqual(play(packet(stripe=STRIPE, dy=dy, **scene)), ("skip", {}))

    def test_conflicting_assignments_and_restrictions(self):
        controls = "Hold ArrowUp or ArrowDown to move the left paddle. Your first move serves."
        goal = "Return the spark eight times. It bounces off the wall on the right."
        for suffix in ("Never return the spark.", "Press ArrowRight to move.",
                       "Move the right paddle too.", "Return the moon with the paddle.",
                       "Catch the spark with your paddle when the light blinks.",
                       "ArrowUp moves the paddle down.", "The arrow keys control the camera."):
            with self.subTest(suffix=suffix):
                text = goal + " " + suffix
                self.assertIsNone(paddle_controls(controls, text))
                self.assertEqual(play(packet(controls, text, side="left")), ("skip", {}))

    def test_wait_applies_to_aliased_paddle_at_clause_end(self):
        goal = "Keep the orb in play. Each return earns a point. Do not move until the countdown ends."
        for mark in (".", ",", "!"):
            controls = f"Press ArrowLeft or ArrowRight to move the bottom bar{mark} Your first move starts play."
            with self.subTest(mark=mark):
                self.assertEqual(play(packet(controls, goal)), ("skip", {}))

    def test_other_games_keep_their_arrow_controls(self):
        for controls, goal in (
                ("Slide the board with ArrowUp, ArrowRight, ArrowDown or ArrowLeft.", "Merge equal tiles."),
                ("ArrowLeft or ArrowRight to move.", "Keep the ship on the platform.")):
            with self.subTest(goal=goal):
                self.assertIsNone(rally_bindings(controls, goal))
                self.assertIsNone(paddle_controls(controls, goal))

    def test_missing_or_busy_inputs(self):
        for state in (dict(program=[dict(keys=["ArrowRight"], start_frame=6, end_frame=17)]),
                      dict(program=[dict(buttons=["left"])]), dict(held={"buttons": ["left"]}),
                      dict(program_left_s=.15), dict(last_action={"ok": False, "frame": 4})):
            obs = packet(stripe=STRIPE)
            for field, value in state.items():
                setattr(obs, field, value)
            with self.subTest(state=state):
                self.assertEqual(play(obs), ("skip", {}))
        obs = packet()
        obs.frames.pop(0)
        self.assertEqual(play(obs), ("skip", {}))


if __name__ == "__main__":
    sys.path[:0] = [str(Path(value).resolve()) for value in sys.argv[1:3]]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    from paddle import paddle_controls, rally_bindings
    unittest.main(argv=sys.argv[:1], verbosity=2)
