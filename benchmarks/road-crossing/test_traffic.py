"""Test road instructions and camera behavior at the organizer decision boundary."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


class RoadWords(unittest.TestCase):
    arrows = "Tap an arrow key to hop one square."
    trip = "Guide your yellow token across traffic from the bottom edge to the top."

    def test_crossing(self):
        controls = "Tap ArrowUp, ArrowDown, ArrowLeft or ArrowRight to hop one space. Wait for gaps in traffic."
        goal = ("Guide the white delivery robot from the bottom to the checkered curb at the top. "
                "Each new row reached safely earns a light. A truck sends you back to the start, "
                "but you keep your lights.")
        for fields in ((controls, goal), (goal, controls), ("", controls + " " + goal)):
            self.assertEqual(road_instructions(*fields), ("ArrowUp", "white"))

    def test_orientation(self):
        wasd = "Move a tile per tap with W/A/S/D."
        cases = [
            (self.arrows, self.trip, "ArrowUp", "yellow"),
            (self.arrows, "Help the pink robot get to the south edge. Dodge trucks.", "ArrowDown", "pink"),
            (wasd, "Move the cyan square from left to right through the traffic.", "d", "cyan"),
            (wasd, "You're the purple runner. Cross to the western curb, avoiding cars.", "a", "purple"),
            (self.arrows, "Guide the orange bird to the far left. Stay clear of red vans.", "ArrowLeft", "orange"),
            (self.arrows, "The marker is lime. Reach the finish at the bottom past moving cars.", "ArrowDown", "lime"),
            ("Tap WASD to step.", "You are blue. Head north across all lanes of traffic.", "w", "blue"),
            ("Each arrow key press moves you one row.", "Take the green frog upward across the traffic.", "ArrowUp", "green"),
            ("Press ArrowRight to advance.", "Get the red dot across the road to the right side. Avoid cars.", "ArrowRight", "red"),
            (self.arrows, "Your magenta piece starts at the top edge. Cross the road to the bottom edge. Avoid traffic.", "ArrowDown", "magenta"),
            (self.arrows, "Take the yellow courier from the left side to the right side avoiding cars moving up or down.", "ArrowRight", "yellow"),
            (self.arrows, "Move the blue triangle down, avoiding oncoming vehicles.", "ArrowDown", "blue"),
            ("Move one lane per tap with W, A, S, and D.", "Walk your pink runner across traffic to the north edge.", "w", "pink"),
        ]
        for keys, goal, action, color in cases:
            with self.subTest(goal=goal):
                self.assertEqual(road_instructions(keys, goal), (action, color))

    def test_no_key(self):
        for controls in (
            "", "Click to walk.", "Tap ArrowLeft or ArrowRight.", "Tap the left arrow.",
            "Use arrows to pan the camera.", "Hold arrows to move continuously.",
            "Tap arrows or WASD to hop.", "Tap ArrowUp to move down.",
            "Tap WASD to hop. W means down.", "Tap an arrow to move. Up and down are reversed.",
            "Tap an arrow to hop, but never press Up.", "Tap arrows to hop. ArrowUp is forbidden.",
            "Tap arrows to hop. Do not move.", "Tap arrows to step only after the signal.",
            "Tap ArrowUp to hop one square down.", "Use left and right arrows to move one tile.",
            "Arrow keys hop one cell. Press down to move up.", "Hold ArrowUp to move one tile.",
        ):
            with self.subTest(controls=controls):
                self.assertIsNone(road_instructions(controls, self.trip))

    def test_no_goal(self):
        for goal in (
            "Guide the player to the top past red trucks.",
            "Guide the white robot or green frog past traffic to the top.",
            "Drive the white car across the road to the top.",
            "Move the white robot through the traffic.", "Guide the cyan marker across a board to the bottom.",
            "Move the white robot to the left or right side of the traffic.",
            "Do not cross the road to the top. The robot is yellow. Avoid traffic.",
            "Cross traffic to the top with the green frog, then ride logs on the river.",
            "Cars move from left to right. Your yellow robot must stay on the curb.",
            "Avoid the green square. Move to the top across lanes of traffic.",
            "Take the red pawn to the top avoiding traffic. Reaching the top makes you lose.",
        ):
            with self.subTest(goal=goal):
                self.assertIsNone(road_instructions(self.arrows, goal))
        self.assertIsNone(road_instructions("Tap ArrowUp to hop up.", "Dodge traffic as a white robot."))


def camera(frame=4, *, color="white", side="top", row=0, twin=False, blocked=False,
           moving=True, pitch=36, missing=False, approaching=False):
    """Render perpendicular vehicle motion with a separate crossing axis."""
    strip = []
    rotations = {"top": Image.Transpose.FLIP_TOP_BOTTOM, "bottom": None,
                 "left": Image.Transpose.ROTATE_270, "right": Image.Transpose.ROTATE_90}
    for tick in range(frame - 3, frame + 1):
        image = Image.new("RGB", (360, pitch * 6), "#333144")
        pen = ImageDraw.Draw(image)
        for index in range(1, 5):
            mid = int((index + .5) * pitch)
            width = round(pitch * .3)
            drift = (tick - frame) * (-3 if index % 2 else 3) if moving else 0
            start = 72 if approaching or index % 2 else 288
            x = (180 if blocked and index == 1 else start) + drift
            pen.rectangle((x - 28, mid - width, x + 28, mid + width), "#cb3d60")
        if not missing:
            y = round((row + .5) * pitch)
            size = round(.26 * pitch)
            for x in ([180, 290] if twin else [180]):
                pen.ellipse((x - size, y - size, x + size, y + size), color)
        if rotations[side] is not None:
            image = image.transpose(rotations[side])
        data = BytesIO()
        image.save(data, format="JPEG", quality=87)
        strip.append((tick / 20, data.getvalue()))
    info = dict(controls="Tap the arrow keys to hop a tile.",
                description=f"Guide your {color} marker across the traffic to the {side} edge.",
                width=image.width, height=image.height, fps=20, grid_frames=4, remaining_s=30 - frame / 20)
    reply = dict(tool="press_key", run_frame=frame - 3, received_frame=frame - 3,
                 ok=True, frame=frame, dropped=[], error=None)
    return Observation(image=strip[-1][1], elapsed_s=frame / 20, frames=strip, frame=frame,
                       info=info, last_action=reply if frame > 4 else {})


def decision(agent, obs):
    action = agent.step(obs, tools(obs.info["width"], obs.info["height"]))
    params = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
    return action.tool, params.get("key")


class Traffic(unittest.TestCase):
    def test_directions(self):
        for side, key, color, pitch in (("top", "ArrowUp", "white", 32),
                                        ("bottom", "ArrowDown", "yellow", 28),
                                        ("left", "ArrowLeft", "cyan", 45),
                                        ("right", "ArrowRight", "lime", 53)):
            with self.subTest(side=side):
                self.assertEqual(decision(Agent(), camera(side=side, color=color, pitch=pitch)), ("press_key", key))

    def test_gap(self):
        player = Agent()
        self.assertEqual(decision(player, camera(blocked=True)), ("skip", None))
        next_view = camera(8)
        next_view.last_action["tool"] = "skip"
        self.assertEqual(decision(player, next_view), ("press_key", "ArrowUp"))

    def test_gap_closes_downstream(self):
        # A car at x=72 moving right at 60 px/s blocks the fourth
        # landing. The immediate next step by itself would be legal.
        self.assertEqual(decision(Agent(), camera(approaching=True)), ("skip", None))

    def test_missing_or_ambiguous(self):
        for case in (dict(moving=False), dict(twin=True), dict(missing=True)):
            self.assertEqual(decision(Agent(), camera(**case)), ("skip", None))

    def test_backpressure(self):
        for effect in ({"held": {"buttons": ["left"]}}, {"held": {"keys": ["ArrowUp"]}},
                       {"program_left_s": .05}, {"frames": []}):
            packet = camera()
            for key, value in effect.items():
                setattr(packet, key, value)
            self.assertEqual(decision(Agent(), packet), ("skip", None))
        bad = camera()
        bad.frames[0] = bad.frames[1]
        self.assertEqual(decision(Agent(), bad), ("skip", None))

    def test_receipt(self):
        for change in (dict(ok=False), dict(tool="skip"), dict(run_frame=2), dict(replaced={"tool": "skip"})):
            player = Agent()
            self.assertEqual(decision(player, camera()), ("press_key", "ArrowUp"))
            obs = camera(8, row=1)
            obs.last_action.update(change)
            self.assertEqual(decision(player, obs), ("skip", None))

    def test_arrival_and_reset(self):
        player = Agent()
        for i, row in enumerate((0, 1, 2, 0, 1, 2, 3, 4), 1):
            self.assertEqual(decision(player, camera(i * 4, row=row)), ("press_key", "ArrowUp"))
        self.assertEqual(decision(player, camera(36, row=5)), ("skip", None))
        self.assertEqual(decision(player, camera(40, row=5)), ("skip", None))

    def test_no_marker_after_step(self):
        player = Agent()
        self.assertEqual(decision(player, camera()), ("press_key", "ArrowUp"))
        self.assertEqual(decision(player, camera(8, missing=True)), ("skip", None))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from gga.protocol import Observation, tools, validate
    from agent import Agent
    from moving_lanes import road_instructions

    result = unittest.main(argv=["traffic"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 12 and not result.skipped
    if passed:
        pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
                for name in ("agent.py", "moving_lanes.py")}
        with args.output.open("x") as stream:
            print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
    sys.exit(0 if passed else 1)
