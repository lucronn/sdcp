"""Exercise game entry through the notebook player's ordinary SDK interface."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw, ImageFont


def picture(label="Press Space to start", *, clock="", marker=0, buttons=()):
    image = Image.new("RGB", (640, 400), "#183753")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=28)
    for point, text in [((320, 200), label), ((570, 20), clock)]:
        draw.text(point, text, font=font, fill="white", anchor="mm")
    for x in buttons:
        draw.polygon([(x - 18, 150), (x + 22, 176), (x - 18, 202)], fill="white")
    if marker:
        draw.ellipse((marker, 170, marker + 44, 214), fill="#ff1010")
        draw.ellipse((470, 270, 508, 308), fill="#10ff10")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=92)
    return buf.getvalue()


PRESS = ("press_key", {"key": "Space"})
SKIP = ("skip", {})
JUMP = "Hit the space bar to get going. That's your jump key too."
DISTANCE = "You run on your own. Jump over obstacles to travel farther."
TARGET = "Hit the red targets. Avoid green targets."
AIM = "Tap Space to get started. Left click to shoot."


def obs(frame=4, controls=JUMP, goal=DISTANCE, *, image=None, receipt=None):
    current = picture() if image is None else image
    return Observation(image=current, elapsed_s=frame / 20, frame=frame,
                       info=dict(controls=controls, description=goal, width=640, height=400,
                                 fps=20, grid_frames=4, remaining_s=30 - frame / 20),
                       frames=[(t / 20, current) for t in range(frame - 3, frame + 1)],
                       last_action=receipt or {})


def accepted(frame=8, tool="press_key", **data):
    return dict(tool=tool, frame=frame, run_frame=frame-3, received_frame=frame-2, ok=True, **data)


class RoundTests(unittest.TestCase):
    def setUp(self):
        self.player = Agent()

    def step(self, observation):
        before = dict(observation.info), list(observation.frames)
        action = self.player.step(observation, tools(640, 400))
        self.assertEqual(before, (observation.info, observation.frames))
        validate(action.tool, action.params, 640, 400)
        return action.tool, action.params

    def test_launch_and_shared_jump(self):
        for text in (JUMP, "Press Space to start and jump.",
                     "Press Space to begin, then press Space for each jump.",
                     "Start with the space bar. Use Space to jump."):
            with self.subTest(text=text):
                self.setUp()
                self.assertEqual(self.step(obs(controls=text)), PRESS)
                self.assertEqual(self.player.unfamiliar.runner.key, "Space")

    def test_launch_in_goal(self):
        self.assertEqual(self.step(obs(controls="Tap Space to jump.",
                                      goal="Hit the space bar to get going. " + DISTANCE)), PRESS)

    def test_start_without_a_complete_plan(self):
        self.assertEqual(self.step(obs(controls="Press Enter to get going. Select a disc.",
                                       goal="Place four discs in a row.",
                                       image=picture("Press Enter to start"))),
                         ("press_key", {"key": "Enter"}))

    def test_named_control(self):
        def click(jpeg):
            self.setUp()
            return self.step(obs(controls="Click START to begin. Left click to shoot.",
                                 goal=TARGET, image=jpeg))
        tool, point = click(picture("START"))
        self.assertEqual(tool, "click")
        self.assertLess(abs(point["x"] - 320), 50)
        self.assertLess(abs(point["y"] - 200), 18)
        self.assertEqual(click(picture("HELP")), SKIP)
        self.assertEqual(click(picture("START", clock="START")), SKIP)

    def test_icon_must_be_unique(self):
        def click(buttons):
            self.setUp()
            return self.step(obs(controls="Give it a click to get started. Left click to shoot.",
                                 goal=TARGET, image=picture("", buttons=buttons)))
        tool, point = click([300])
        self.assertEqual(tool, "click")
        self.assertTrue(280 < point["x"] < 325 and 150 < point["y"] < 202)
        self.assertEqual(click([]), SKIP)
        self.assertEqual(click([190, 410]), SKIP)

    def test_guarded_and_conflicting_instructions(self):
        for start in ("Do not press Space to start.", "If paused, press Space to start.",
                      "Press Space to restart.", "Press Space to start unless the board is locked.",
                      "Press Space or Enter to begin.", "Press Space to start. Tap Enter to get going.",
                      "Press Space to start. Click to begin.", "Press Space to start only after the bell.",
                      "Press Space to start, then tap Enter to begin.",
                      "Press Space when the game ends.", "Never hit the space bar first.", ""):
            with self.subTest(start=start):
                self.setUp()
                self.assertEqual(self.step(obs(controls=start + " Use Space to jump.")), SKIP)
        self.setUp()
        self.assertEqual(self.step(obs(goal="Press Enter to start. " + DISTANCE)), SKIP)

    def test_need_a_current_waiting_picture(self):
        for jpeg in (picture("3"), picture(""), picture("Press Enter to start"),
                     picture("", marker=140), b"", b"bad frame"):
            self.setUp()
            self.assertEqual(self.step(obs(image=jpeg)), SKIP)
        for change in ("stale", "moving", "short", "held", "queued", "program"):
            self.setUp()
            packet = obs()
            if change == "stale":
                packet.frames[-1] = (0, packet.image)
            if change == "moving":
                packet.frames[0] = (.05, picture(marker=100))
            if change == "short":
                packet.frames = packet.frames[-1:]
            if change == "held":
                packet.held = {"keys": ["Space"]}
            if change == "queued":
                packet.program = [{"keys": ["Space"]}]
            if change == "program":
                packet.program_left_s = .2
            self.assertEqual(self.step(packet), SKIP)

    def aim(self, frame, **kwargs):
        return obs(frame, AIM, TARGET, **kwargs)

    def test_release_and_transition(self):
        self.assertEqual(self.step(self.aim(4)), PRESS)
        active = picture("", marker=110)
        packet = self.aim(8, receipt=accepted(), image=active)
        packet.held = {"keys": ["Space"]}
        self.assertEqual(self.step(packet), SKIP)
        for frame, fields in ((12, {"held": {"keys": ["Space"]}}),
                              (16, {"program": [{"keys": ["Space"]}]}),
                              (20, {"program_left_s": .2})):
            packet = self.aim(frame, image=active)
            for k, v in fields.items():
                setattr(packet, k, v)
            self.assertEqual(self.step(packet), SKIP)
        self.assertEqual(self.step(self.aim(24, image=active))[0], "click")

    def test_bad_receipt_blocks_play(self):
        for receipt in ({}, accepted(tool="click"), accepted(notice="timeout"), accepted(frame=4),
                        dict(accepted(), ok=False), accepted(dropped=[{"code": "input_failed"}]),
                        dict(accepted(), run_frame=2)):
            self.setUp()
            self.assertEqual(self.step(self.aim(4)), PRESS)
            for frame in (8, 12, 20, 40):
                self.assertEqual(self.step(self.aim(frame, receipt=receipt, image=picture("", marker=135))), SKIP)

    def test_clock_and_repeated_frames_do_not_rearm(self):
        self.assertEqual(self.step(self.aim(4)), PRESS)
        for frame in (8, 12, 16, 16, 20, 40, 60, 80):
            packet = self.aim(frame, image=picture(clock=str(frame)),
                              receipt=accepted(frame, "press_key" if frame == 8 else "skip"))
            self.assertEqual(self.step(packet), SKIP)

    def test_late_delivery(self):
        self.assertEqual(self.step(self.aim(4)), PRESS)
        active = picture("", marker=105)
        self.assertEqual(self.step(self.aim(12, image=active, receipt=accepted(12))), SKIP)
        self.assertEqual(self.step(self.aim(16, image=active))[0], "click")

    def test_start_key_is_not_a_retry_timer(self):
        self.assertEqual(self.step(obs()), PRESS)
        for frame in range(8, 124, 4):
            receipt = accepted(frame, "press_key" if frame == 8 else "skip")
            self.assertEqual(self.step(obs(frame, image=picture(clock=str(frame)), receipt=receipt)), SKIP)

    def test_refusal_or_missing_receipt_keeps_the_gate_closed(self):
        for ack in ({}, accepted(tool="click"), dict(accepted(), ok=False),
                    accepted(replaced={"tool": "press_key"})):
            self.setUp()
            self.assertEqual(self.step(obs()), PRESS)
            self.assertEqual(self.step(obs(8, receipt=ack, image=picture("", marker=120))), SKIP)
            self.assertEqual(self.step(obs(12, receipt=accepted(12), image=picture("", marker=120))), SKIP)
            self.assertIsNotNone(self.player.unfamiliar.entry)

    def test_handoff_needs_acceptance_release_and_a_changed_scene(self):
        self.assertEqual(self.step(obs()), PRESS)
        current = self.player.unfamiliar
        self.assertIsNotNone(current.entry)
        waiting = obs(8, receipt=accepted())
        waiting.held = {"keys": ["Space"]}
        self.assertEqual(self.step(waiting), SKIP)
        self.assertEqual(self.step(obs(12, image=picture(clock="12"))), SKIP)
        self.assertIsNotNone(current.entry)
        active = obs(16, image=picture("", marker=118))
        active.program = [{"keys": ["Space"]}]
        self.assertEqual(self.step(active), SKIP)
        self.assertIsNotNone(current.entry)
        self.assertEqual(self.step(obs(20, image=active.image)), SKIP)
        self.assertIsNone(current.entry)
        self.assertIsNotNone(current.runner)

    def test_launch_and_landing_are_different_actions(self):
        def scene(top, label=""):
            im = Image.open(BytesIO(picture(label))).convert("RGB")
            ImageDraw.Draw(im).rectangle((90, top, 123, top + 35), fill="white")
            buf = BytesIO()
            im.save(buf, "JPEG", quality=94)
            return buf.getvalue()

        for jumped in (False, True):
            self.setUp()
            self.assertEqual(self.step(obs(image=scene(180, "Press Space to start"))), PRESS)
            self.assertEqual(self.step(obs(8, receipt=accepted(), image=scene(180))), SKIP)
            for frame, top in ((12, 105), (16, 135)):
                self.assertEqual(self.step(obs(frame, image=scene(top if jumped else 180))), SKIP)
            reply = self.step(obs(20, image=scene(180)))
            self.assertEqual(reply, PRESS if jumped else SKIP)
            self.assertIsNone(self.player.unfamiliar.entry)
            self.assertEqual(self.step(obs(24, image=scene(180))), SKIP)

    def test_episode_and_reload(self):
        self.assertEqual(self.step(self.aim(4)), PRESS)
        dropped = {"dropped": [{"code": "reload"}]}
        self.assertEqual(self.step(self.aim(8, receipt=dropped, image=picture("", marker=105))), SKIP)
        self.assertEqual(self.step(obs()), PRESS)
        self.assertEqual(self.step(obs(frame=8, receipt=accepted())), SKIP)
        self.assertEqual(self.step(obs(controls="Press Enter to get started. Space to jump.",
                                       image=picture("Press Enter to start"))),
                         ("press_key", {"key": "Enter"}))


if __name__ == "__main__":
    modules, kit, output = (Path(p).resolve() for p in sys.argv[1:])
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    sys.path[:0] = [str(modules), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    result = unittest.main(argv=["rounds"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 16 or result.skipped:
        sys.exit(1)
    hashes = {name: sha256((modules / name).read_bytes()).hexdigest()
              for name in ("agent.py", "directed.py", "targeting.py")}
    with output.open("x") as stream:
        print(json.dumps(dict(modules=hashes, tests=result.testsRun, passed=True), indent=2), file=stream)
