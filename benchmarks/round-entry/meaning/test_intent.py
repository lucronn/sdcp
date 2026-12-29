"""Check the first action for independently phrased event, gesture and purpose roles."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


TURN = "Click a column to drop a disc."
GOAL = "Connect four discs in a row on the board."
FIRE = "Use the left mouse button to shoot."
RANGE = "Hit red targets and avoid green targets."
ENTER = ("press_key", {"key": "Enter"})
SPACE = ("press_key", {"key": "Space"})
WAIT = ("skip", {})


def act(controls, description, sign="Enter", triangles=()):
    image = Image.new("RGB", (640, 400), "#243642")
    draw = ImageDraw.Draw(image)
    if sign:
        draw.text((320, 210), sign, font=ImageFont.load_default(size=30), anchor="mm", fill="white")
    for x in triangles:
        draw.polygon(((x, 157), (x + 67, 202), (x, 247)), fill="white")
    data = BytesIO()
    image.save(data, "JPEG", quality=91)
    jpeg = data.getvalue()
    obs = Observation(frame=4, image=jpeg, elapsed_s=.2, frames=[(i / 20, jpeg) for i in range(1, 5)],
                      info=dict(controls=controls, description=description, width=640, height=400,
                                fps=20, grid_frames=4, remaining_s=29.8))
    result = Agent().step(obs, tools(640, 400))
    return result.tool, validate(result.tool, result.params, 640, 400)


class LaunchIntent(unittest.TestCase):
    def test_nominal_input_at_either_end(self):
        for command in ("The session begins with one press of Return.",
                        "Launch the level with a single tap on Enter.",
                        "The game begins when you hit Return.",
                        "Tapping Enter gets you started.",
                        "Press Enter and the contest begins.",
                        "The first game opens with an Enter key press."):
            with self.subTest(command=command):
                self.assertEqual(act(command + " " + TURN, GOAL), ENTER)
                self.assertEqual(act(TURN, GOAL + " " + command), ENTER)

    def test_configuration_and_launch(self):
        for sentence in ("With the preset settings unchanged, press Enter to get the match going.",
                         "To begin, accept the standard setup by tapping Enter.",
                         "Keep the standard settings and press Enter to start."):
            with self.subTest(sentence=sentence):
                self.assertEqual(act(sentence + " " + TURN, GOAL), ENTER)

    def test_icon_as_specifier_or_target(self):
        for start in ("The match starts with a click on the white triangle that faces right.",
                      "To begin, tap Play, the right-pointing white triangle.",
                      "Clicking the white Play symbol launches the match.",
                      "Left-click the Play icon shaped like a right-facing triangle to launch.",
                      "Click the white, right-pointing triangle to start the level."):
            with self.subTest(start=start):
                action, target = act(FIRE, start + " " + RANGE, "", (243,))
                self.assertEqual(action, "click")
                self.assertTrue(243 < target["x"] < 310 and 158 <= target["y"] < 246)
                self.assertEqual(act(start + " " + FIRE, RANGE, "", (200, 343)), WAIT)

    def test_play_symbol_and_location(self):
        request = "Click the bright right-facing triangle to open the "
        for place in ("arena", "lake", "rink"):
            action, _ = act(FIRE, request + place + ". " + RANGE, "", (243,))
            self.assertEqual(action, "click")
        for place in ("menu", "calendar", "settings", "preview", "next arena", "park after the signal"):
            self.assertEqual(act(FIRE, request + place + ". " + RANGE, "", (243,)), WAIT)
        self.assertEqual(act(FIRE, request + "arena. " + RANGE, "", (200, 380)), WAIT)

    def test_unrelated_or_incompatible_shapes(self):
        self.assertEqual(act("Click the white triangle facing right. " + FIRE, RANGE, "", (243,)), WAIT)
        for target in ("triangle", "white triangle", "red triangle pointing right",
                       "white triangle facing left", "Play, the white triangle pointing left",
                       "white triangle pointing right or the green play icon"):
            with self.subTest(target=target):
                self.assertEqual(act(f"Click the {target} to begin. " + FIRE, RANGE, "", (243,)), WAIT)

    def test_conditions_and_restrictions(self):
        for instruction in ("The session begins with a tap on Enter once the sign turns amber.",
                            "To begin, leave the defaults and press Enter only after the host joins.",
                            "Launch the game with one press of Return or Space.",
                            "After your loss the match opens with a tap on Enter.",
                            "Start the next game with a press of Enter.",
                            "Do not start with a tap on Enter.", "Tap Enter to start the timer.",
                            "Use Enter to open the options.", "Enter gets the conveyor moving."):
            with self.subTest(instruction=instruction):
                self.assertEqual(act(instruction + " " + TURN, GOAL), WAIT)

    def test_conflicting_launch_in_other_field(self):
        for instruction in ("The session begins with a press of Space.", "The round is locked.",
                            "The game begins when everyone is ready.", "Starting requires a signal.",
                            "The game starts after the first buzzer.", "Enter is not yet enabled."):
            with self.subTest(instruction=instruction):
                self.assertEqual(act("Start with one tap on Enter. " + TURN, GOAL + " " + instruction), WAIT)

    def test_transfer_controls_can_describe_pickup_and_release(self):
        controls = "Start the session with a tap on Space. Pick up a red ball with the left button."
        goal = "Release the ball over the blue square to score."
        self.assertEqual(act(controls, goal, "Space"), SPACE)

    def test_other_player_and_release(self):
        play = "Click a vacant square to sandwich white pieces between black pieces."
        goal = "Play as black. Finish with the majority. The opponent plays white."
        self.assertEqual(act(play, "The match opens with a tap on Space. " + goal, "Space"), SPACE)
        self.assertEqual(act(play, "The match opens with a tap on Space. " + goal, "Enter"), WAIT)

    def test_motion_of_an_automatic_runner(self):
        controls = "A tap on Space gets your runner moving. Press Space to jump."
        self.assertEqual(act(controls, "Your runner moves automatically. Clear each hurdle.", "Space"), SPACE)
        self.assertEqual(act("Hold Space to get moving. Use Space to jump.",
                             "Your runner moves automatically. Clear each hurdle.", "Space"), WAIT)


if __name__ == "__main__":
    modules, kit, output = (Path(arg).resolve() for arg in sys.argv[1:])
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["intent"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.skipped or result.testsRun != 10:
        sys.exit(1)
    pins = {"agent.py": sha256((modules / "agent.py").read_bytes()).hexdigest()}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
