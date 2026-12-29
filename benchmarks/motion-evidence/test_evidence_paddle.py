"""Exercise return instructions, bright trails and court edges on JPEG observations."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import unittest

from PIL import Image, ImageDraw


def recorded(name, count):
    here = Path(__file__).resolve().parent
    archive = Path("motion-roles/transfer/cameras") / f"{name}.tar.xz"
    benchmarks = here.parent
    if not (benchmarks / archive).is_file():
        benchmarks = here.parents[2] / "sdcp-progress" / "benchmarks"
    folder = f"pairs/{name}-trial"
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


def court(x, y, *, side="bottom", scenery=False, edges="open", color="#ffb838", twin=False):
    image = Image.new("RGB", (400, 250), "#172136")
    draw = ImageDraw.Draw(image)
    if scenery:
        draw.polygon([(135, 220), (135, 200), (190, 180), (263, 190), (263, 220)], "#754554")
    if edges == "rails":
        for column in (14, 382):
            draw.rectangle((column, 12, column + 3, 245), "#81b6cd")
    if edges == "margins":
        for column in (0, 308):
            draw.rectangle((column, 0, column + 91, 249), "#754554")
    draw.rectangle((163, 225, 236, 233), "#50ead0")
    for center in ((x, 399 - x) if twin else (x,)):
        draw.ellipse((center - 6, y - 6, center + 6, y + 6), color)
    if side in ("left", "top"):
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if side in ("left", "right"):
        image = image.transpose(Image.Transpose.TRANSPOSE)
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=94)
    return buffer.getvalue()


def packet(goal="Return the ball with your paddle.", *, side="bottom", x=135, dx=0, dy=0,
           launch="Your first move starts play.", **scene):
    vertical = side in ("left", "right")
    keys = "Up or Down" if vertical else "Left or Right"
    controls = f"Hold {keys} to move the paddle. " + launch
    frames = [(i / 20, court(x + (i - 4) * dx, 112 + (i - 4) * dy, side=side, **scene))
              for i in range(1, 5)]
    width, height = (250, 400) if vertical else (400, 250)
    info = dict(width=width, height=height, controls=controls, description=goal, fps=20, grid_frames=4)
    return Observation(frame=4, elapsed_s=.2, frames=frames, image=frames[-1][1], info=info,
                       held={}, last_action={}, program=[], program_left_s=0)


def play(obs, player=None):
    size = obs.info["width"], obs.info["height"]
    action = (player or Agent()).step(obs, tools(*size))
    validate(action.tool, action.params, *size)
    return action.tool, action.params


class PaddleEvidence(unittest.TestCase):
    def assert_stroke(self, action, key):
        tool, params = action
        self.assertEqual(tool, "hold_keys")
        self.assertEqual(params["keys"], [key])
        self.assertIn(params["duration_ms"], (50, 100, 150))

    def test_recorded_disc_touching_far_edge_marks(self):
        player = Agent()
        actions = [play(obs, player) for obs in recorded("amber", 8)]
        self.assert_stroke(actions[0], "ArrowDown")
        self.assertEqual(actions[1], ("skip", {}))
        self.assert_stroke(actions[-1], "ArrowUp")

    def test_recorded_bright_disc_with_dimmer_moving_trail(self):
        player = Agent()
        for obs in recorded("silver", 6):
            action = play(obs, player)
            if obs.frame in (12, 16, 20, 24):
                self.assert_stroke(action, "ArrowLeft")

    def test_unfamiliar_return_objects_and_orientations(self):
        for side, key in (("left", "ArrowUp"), ("right", "ArrowUp"),
                          ("bottom", "ArrowLeft"), ("top", "ArrowLeft")):
            for verb, name in (("Catch", "golden ember"), ("Return", "amber fleck"),
                               ("Meet", "spark"), ("Bounce", "gold mote")):
                goal = f"{verb} the {name} with your {side} paddle. Each return lights a lamp."
                with self.subTest(side=side, name=name):
                    self.assert_stroke(play(packet(goal, side=side)), key)
        obs = packet("Block the amber moon with your paddle.", x=265,
                     launch="Your first key press sets the moon in motion.")
        self.assert_stroke(play(obs), "ArrowRight")

    def test_conflicting_and_conditional_goals(self):
        controls = "Hold Left or Right to move the paddle. The first move serves."
        for goal in ("Catch the gold star and the pink moon.", "Never catch the amber star.",
                     "Catch the star only when the green light is on.", "A return lights a lamp.",
                     "Catch the gold star. Return the blue gem.", "Catch the gem. Avoid the red mine.",
                     "Catch the gem. Each hit costs one point."):
            with self.subTest(goal=goal):
                self.assertIsNone(paddle_controls(controls, goal))
        self.assertIsNone(paddle_controls("Hold Up or Down to move the camera.",
                                          "Return the amber star with your paddle."))

    def test_named_object_requires_matching_evidence(self):
        goal = "Catch the golden ember with the paddle."
        for scene in (dict(color="#3582ff"), dict(color="#3582ff", dy=5), dict(twin=True),
                      dict(twin=True, dy=5), dict(launch="The next round starts automatically.")):
            with self.subTest(scene=scene):
                self.assertEqual(play(packet(goal, **scene)), ("skip", {}))
        self.assert_stroke(play(packet(goal, dy=5, x=281)), "ArrowRight")

    def test_painted_background_cannot_reflect_a_flight(self):
        for edges in ("open", "rails"):
            for x, dx, key in ((168, -4, "ArrowLeft"), (231, 4, "ArrowRight")):
                with self.subTest(x=x, edges=edges):
                    obs = packet(x=x, dx=dx, dy=5, scenery=True, edges=edges)
                    self.assert_stroke(play(obs), key)

    def test_real_margin_and_observed_crossing(self):
        # A visible step along the court predicts a bounce back to the right.
        self.assert_stroke(play(packet(x=108, dx=-8, dy=5, edges="margins")), "ArrowRight")
        # Once the ball passes that step, using it as a barrier would reverse
        # the correction. The visible flight continues toward the left.
        self.assert_stroke(play(packet(x=83, dx=-8, dy=5, edges="margins")), "ArrowLeft")

    def test_missing_frames_and_input_queue(self):
        goal = "Return the amber spark with your paddle."
        obs = packet(goal)
        obs.frames.pop(0)
        self.assertEqual(play(obs), ("skip", {}))
        for state in (dict(held={"keys": ["ArrowLeft"]}), dict(program_left_s=.15),
                      dict(last_action={"frame": 4, "ok": True, "replaced": True})):
            obs = packet(goal, x=168, dx=-4, dy=5, scenery=True, edges="rails")
            for key, value in state.items():
                setattr(obs, key, value)
            with self.subTest(state=state):
                self.assertEqual(play(obs), ("skip", {}))


if __name__ == "__main__":
    sys.path[:0] = [str(Path(value).resolve()) for value in sys.argv[1:3]]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    from paddle import paddle_controls
    unittest.main(argv=sys.argv[:1], verbosity=2)
