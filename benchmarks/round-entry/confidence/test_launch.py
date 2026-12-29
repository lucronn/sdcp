"""Read activity complements and constraints through the ordinary SDK entry point."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


TURN = "Click an empty square to flip rival discs."
BOARD = "Capture a majority of discs on the board."
AIM = "Left-click to shoot."
TARGETS = "Hit orange targets. Avoid blue targets."
ENTER = "press_key", {"key": "Enter"}
SPACE = "press_key", {"key": "Space"}
WAIT = "skip", {}


def picture(sign, icons=(), active=False):
    image = Image.new("RGB", (640, 400), "#192e44")
    draw = ImageDraw.Draw(image)
    if sign:
        draw.text((320, 210), sign, font=ImageFont.load_default(size=30), anchor="mm", fill="white")
    for x in icons:
        draw.polygon(((x, 157), (x + 67, 202), (x, 247)), fill="white")
    if active:
        draw.ellipse((128, 151, 177, 200), fill="orange")
        draw.ellipse((480, 283, 513, 316), fill="blue")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=91)
    return buf.getvalue()


def step(controls, description, sign="Enter", icons=(), *, player=None, frame=4, receipt=None, active=False):
    jpeg = picture(sign, icons, active)
    obs = Observation(frame=frame, image=jpeg, elapsed_s=frame / 20,
                      frames=[(i / 20, jpeg) for i in range(frame - 3, frame + 1)],
                      last_action=receipt or {},
                      info=dict(controls=controls, description=description, width=640, height=400,
                                fps=20, grid_frames=4, remaining_s=30 - frame / 20))
    action = (player or Agent()).step(obs, tools(640, 400))
    return action.tool, validate(action.tool, action.params, 640, 400)


class LaunchGrammar(unittest.TestCase):
    def test_activity_as_noun_or_gerund(self):
        for launch in ("Tap Return to start the search.", "Press Enter to begin exploring the grid.",
                       "The hunt begins with a single tap of Enter.",
                       "Start the survey by tapping Return.", "Hit Enter to begin sweeping the board."):
            with self.subTest(launch=launch):
                self.assertEqual(step(launch + " " + TURN, BOARD), ENTER)
                self.assertEqual(step(TURN, launch + " " + BOARD), ENTER)
                self.assertEqual(step(TURN, launch + " " + BOARD, "Space"), WAIT)

    def test_defaults_and_in_play(self):
        for launch in ("With the standard choices unchanged, tap Return to play.",
                       "Put the game into play by pressing Enter.",
                       "One tap on Return puts the board in play."):
            with self.subTest(launch=launch):
                self.assertEqual(step(launch + " " + TURN, BOARD), ENTER)

    def test_motion_of_the_runner(self):
        play = "Use Space to hop over barriers."
        goal = "Your runner moves automatically. Travel as far as possible."
        for launch in ("A press of Space sends you running.", "Space sets the runner in motion."):
            with self.subTest(launch=launch):
                self.assertEqual(step(play, launch + " " + goal, "Space"), SPACE)
                self.assertEqual(step(play, "After a whistle, " + launch.lower() + " " + goal, "Space"), WAIT)
        self.assertEqual(step("Space sends you over the hurdles. " + play, goal, "Space"), WAIT)
        self.assertEqual(step("Enter sends you running. " + TURN, BOARD), WAIT)

    def test_let_go_describes_gameplay(self):
        play = "Pick up a ball with the mouse. Let go inside its box."
        goal = "Move the purple ball to the yellow box."
        self.assertEqual(step(play, "Enter gets play going. " + goal), ENTER)
        self.assertEqual(step(play, goal), WAIT)
        self.assertEqual(step(play, "Enter gets play going once the bell rings. " + goal), WAIT)

    def test_symbol_and_its_purpose(self):
        for launch in ("Open the rink by tapping the Play icon.",
                       "To begin, click the bright triangle facing right on the Play button.",
                       "Click the white Play triangle to launch your patrol."):
            with self.subTest(launch=launch):
                action, point = step(AIM, launch + " " + TARGETS, "", (212,))
                self.assertEqual(action, "click")
                self.assertTrue(212 < point["x"] < 279 and 157 < point["y"] < 247)
                self.assertEqual(step(AIM, launch + " " + TARGETS, "", (212, 395)), WAIT)

    def test_gameplay_and_nonplay_purposes(self):
        for other in ("start the timer", "start the countdown", "begin the preview", "start a move",
                      "launch a missile", "start the attack", "start searching the menu",
                      "open the settings", "put a disc in play", "start scoring"):
            with self.subTest(other=other):
                self.assertEqual(step(f"Tap Enter to {other}. " + TURN, BOARD), WAIT)
                self.assertEqual(step(AIM, f"Click the Play triangle to {other}. " + TARGETS, "", (212,)), WAIT)

    def test_qualified_input(self):
        for launch in ("Press Enter to start the search only when ready.",
                       "Use the preset choices and do not tap Enter to play.",
                       "Put the board in play with Enter or Space.", "Press Enter to start the next search.",
                       "Tap Enter to begin searching. The game is locked.",
                       "Tap Enter to start the hunt. The hunt is locked.",
                       "Press Enter to start exploring. The launch is forbidden.",
                       "Tap Enter to begin exploring. Press Space to start the game.",
                       "After a loss, tap Enter to start exploring again."):
            with self.subTest(launch=launch):
                self.assertEqual(step(launch + " " + TURN, BOARD), WAIT)
        for launch in ("Open the rink by tapping the Play icon after a signal.",
                       "Click the white triangle pointing right on the Settings button to start.",
                       "Click the bright triangle facing left on the Play button to start.",
                       "Do not click the white Play triangle to launch the hunt."):
            with self.subTest(launch=launch):
                self.assertEqual(step(AIM, launch + " " + TARGETS, "", (212,)), WAIT)

    def test_wait_for_the_effect_of_a_new_launch(self):
        player = Agent()
        controls = "Tap Return to start the hunt. " + AIM
        self.assertEqual(step(controls, TARGETS, player=player), ENTER)
        receipt = dict(tool="press_key", frame=8, run_frame=5, received_frame=6, ok=True)
        self.assertEqual(step(controls, TARGETS, player=player, frame=8, receipt=receipt), WAIT)
        self.assertEqual(step(controls, TARGETS, player=player, frame=12), WAIT)
        self.assertEqual(step(controls, TARGETS, "", player=player, frame=16, active=True)[0], "click")


if __name__ == "__main__":
    modules, kit, output = (Path(arg).resolve() for arg in sys.argv[1:])
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["launch"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.skipped or result.testsRun != 8:
        sys.exit(1)
    pins = {"agent.py": sha256((modules / "agent.py").read_bytes()).hexdigest()}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
