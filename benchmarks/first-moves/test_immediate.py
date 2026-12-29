"""Exercise first clicks, continuing play and exclusions through the organizer SDK."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import unittest

from PIL import Image, ImageDraw


GOAL = "Catch six floating blue balls within 20 seconds. The timer begins on your first click."
CONTROLS = "Left-click inside the round blue ball. Avoid green and red mines."


def camera(folder, count):
    rows = json.loads((folder / "pictures.json").read_bytes())
    requests = (folder / "camera-requests.jsonl").read_bytes().splitlines()
    for row, request in zip(rows[:count], map(json.loads, requests[:count]), strict=True):
        frames = []
        for t, digest in row["recent"]:
            jpeg = (folder / "pictures" / f"{digest}.jpg").read_bytes()
            if sha256(jpeg).hexdigest() != digest:
                raise ValueError("Camera image mismatch")
            frames.append((t, jpeg))
        if row["frame"] != request["frame"] or row["image"] != row["recent"][-1][1]:
            raise ValueError("Camera frame mismatch")
        yield Observation(frame=row["frame"], elapsed_s=row["seconds"], frames=frames,
                          image=frames[-1][1], held=row["held"], **request["fields"])


def packet(goal=GOAL, controls=CONTROLS, positions=(96, 96, 97, 97), hazard=None):
    frames = []
    for i, x in enumerate(positions):
        image = Image.new("RGB", (320, 180), "#202431")
        draw = ImageDraw.Draw(image)
        draw.ellipse((x - 18, 72, x + 18, 108), fill="#3991f8")
        draw.ellipse((194, 120, 212, 138), fill="#22c056")
        if hazard:
            y = hazard(i)
            if y is not None:
                draw.ellipse((90, y - 8, 106, y + 8), fill="#dd2630")
        data = BytesIO()
        image.save(data, "JPEG", quality=96, subsampling=0)
        frames.append(((i + 1) / 20, data.getvalue()))
    info = dict(width=320, height=180, fps=20, grid_frames=4, description=goal, controls=controls)
    return Observation(frame=4, elapsed_s=.2, frames=frames, image=frames[-1][1], info=info)


def play(obs, player=None):
    size = obs.info["width"], obs.info["height"]
    action = (player or Agent()).step(obs, tools(*size))
    validate(action.tool, action.params, *size)
    return action


class ImmediateClicks(unittest.TestCase):
    def assert_click(self, action, x, y, tolerance=3):
        self.assertEqual(action.tool, "click")
        self.assertEqual(action.params.get("button", "left"), "left")
        self.assertAlmostEqual(action.params["x"], x, delta=tolerance)
        self.assertAlmostEqual(action.params["y"], y, delta=tolerance)

    def test_camera_opening_and_reacquisition(self):
        for run in ("strike-proof", "strike-trial"):
            obs = next(camera(archive / "fresh/pairs" / run, 1))
            self.assert_click(play(obs), 226, 150)
        player = Agent()
        actions = [play(obs, player) for obs in camera(archive / "fresh/pairs/strike-proof", 8)]
        self.assertEqual([action.tool for action in actions[1:7]], ["skip"] * 6)
        self.assert_click(actions[7], 436, 301, 6)

    def test_prior_target_and_release(self):
        player = Agent()
        first, held, next_target = camera(archive / "known/pairs/aim-trial", 3)
        self.assert_click(play(first, player), 290, 108)
        self.assertEqual(play(held, player).tool, "skip")
        self.assert_click(play(next_target, player), 179, 328)

    def test_object_references_across_fields(self):
        obs = next(camera(archive / "fresh/pairs/strike-trial", 1))
        for goal, controls in (
            ("Collect the drifting gold stars and steer clear of the red mines.",
             "Click a star to score. Your first hit starts the timer."),
            ("Go for the gold stars as they zip across the screen. Leave the red mines alone!",
             "The clock starts when you click your first star. Keep clicking stars to rack up points."),
        ):
            with self.subTest(controls=controls):
                obs.info.update(description=goal, controls=controls)
                self.assert_click(play(obs), 226, 150)
                for extra in (" Never click the gold star.", " Avoid blue stars.", " Click the red mines."):
                    obs.info["description"] = goal + extra
                    self.assertEqual(play(obs).tool, "skip")
                obs.info.update(description=goal, controls=re.sub(r"\bstar(s?)\b", r"ball\1", controls))
                self.assertEqual(play(obs).tool, "skip")
        self.assert_click(play(packet(goal="Collect blue balls. Stay away from green circles.",
                                      controls="The game begins on your first hit. Click a ball.")), 98, 90)

    def test_stationary_row_cannot_form_a_moving_track(self):
        obs = packet()
        frames = []
        for index, (time, _) in enumerate(obs.frames):
            image = Image.new("RGB", (320, 180), "#202431")
            draw = ImageDraw.Draw(image)
            # Repeated glyphs and a changing background can resemble a track
            # even though each object stays at the same location.
            for x in range(80, 160, 20):
                draw.rectangle((x, 76, x + 12, 92), fill="#3991f8")
            draw.rectangle((200 + index, 120, 210 + index, 130), fill="white")
            data = BytesIO()
            image.save(data, "JPEG", quality=96, subsampling=0)
            frames.append((time, data.getvalue()))
        obs.frames = frames
        obs.image = frames[-1][1]
        self.assertEqual(play(obs).tool, "skip")

    def test_quantized_motion(self):
        self.assert_click(play(packet()), 98, 90)
        self.assert_click(play(packet(goal="Hit blue balls. First hit starts play.")), 98, 90)
        for positions in ((97,) * 4, (96, 147, 97, 97), (97, 96, 96, 97)):
            self.assertEqual(play(packet(positions=positions)).tool, "skip")

    def test_separate_or_conflicting_commands(self):
        self.assertEqual(play(packet(goal="Click to start. Hit moving blue balls.")).tool, "skip")
        for extra in ("Press Space to start.", "Never shoot blue balls.", "Shoot red targets.",
                      "Don't click.", "Only click if a light flashes.", "Right-click the blue ball."):
            with self.subTest(extra=extra):
                self.assertEqual(play(packet(controls=CONTROLS + " " + extra)).tool, "skip")

    def test_secondary_hazard_across_entire_delay(self):
        # The red hazard reaches the click after the midpoint of the delay.
        for hazard in (lambda i: 20 + i * 10, lambda i: 90, lambda i: 60 if i < 3 else None):
            self.assertEqual(play(packet(hazard=hazard)).tool, "skip")

    def test_pending_and_failed_receipts(self):
        for receipt in ({}, {"ok": False}, {"ok": True, "dropped": [{"code": "input_failed"}]},
                        {"ok": True, "replaced": True}, {"ok": True, "run_frame": 9}):
            player = Agent()
            first, second = camera(archive / "fresh/pairs/strike-trial", 2)
            self.assertEqual(play(first, player).tool, "click")
            second.last_action = dict(tool="click", frame=8, received_frame=5, run_frame=5)
            second.last_action.update(receipt)
            self.assertEqual(play(second, player).tool, "skip")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("modules", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    archive = args.archive or args.modules.parent / "archive"
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent
    from gga.protocol import Observation, tools, validate
    unittest.main(argv=sys.argv[:1], verbosity=2)
