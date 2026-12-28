"""Exercise the packaged player with organizer packets and JPEG menus."""
from io import BytesIO
import unittest

from PIL import Image, ImageDraw, ImageFont

from agent import Agent
from gga.protocol import tools, validate
import test_drag
import test_targeting


def menu(size, style):
    im = Image.new("RGB", size, "#ececf2")
    draw = ImageDraw.Draw(im)
    if style == "triangle":
        draw.rounded_rectangle((125, 60, 195, 120), radius=9, fill="#283c51")
        draw.polygon([(150, 75), (174, 90), (150, 105)], fill="white")
    if style == "word":
        draw.text((52, 139), "START", fill="#1b2333", font=ImageFont.load_default(size=25))
    buf = BytesIO()
    im.save(buf, "JPEG", quality=93)
    return buf.getvalue()


def packet(frame, start="Press Space to start.", *, drag=False, title=None, receipt=None):
    obs = test_drag.observation(test_drag.picture()) if drag else test_targeting.request()
    obs.info["controls"] = start + " " + obs.info["controls"]
    images = [jpeg for _, jpeg in obs.frames]
    if title:
        images = [menu((obs.info["width"], obs.info["height"]), title)] * 4
    obs.frame = frame
    obs.elapsed_s = frame / 20
    obs.frames = [((frame - len(images) + i + 1) / 20, jpeg) for i, jpeg in enumerate(images)]
    obs.image = images[-1]
    obs.last_action = receipt or {}
    return obs


def applied(tool="press_key", frame=8, **extra):
    return dict(tool=tool, frame=frame, ok=True, **extra)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.player = Agent()

    def step(self, obs):
        size = obs.info["width"], obs.info["height"]
        result = self.player.step(obs, tools(*size))
        validate(result.tool, result.params, *size)
        return result

    def start_key(self, drag=False):
        action = self.step(packet(4, title="plain", drag=drag))
        self.assertEqual((action.tool, action.params), ("press_key", {"key": "Space"}))
        self.assertEqual(self.step(packet(8, drag=drag, receipt=applied())).tool, "skip")

    def test_key_then_aim_and_preserve_original_observation(self):
        self.start_key()
        obs = packet(12)
        original = dict(obs.info), list(obs.frames)
        aim = self.step(obs)
        self.assertEqual(aim.tool, "click")
        self.assertAlmostEqual(aim.params["x"], 120, delta=2)
        self.assertEqual((obs.info, obs.frames), original)

    def test_click_visible_menu_then_play(self):
        for start, style, center in (("Click to start.", "triangle", (160, 90)),
                                     ("Click START to begin.", "word", (90, 153))):
            with self.subTest(start=start):
                self.player = Agent()
                action = self.step(packet(4, start, title=style))
                self.assertEqual(action.tool, "click")
                for axis, expected in zip(("x", "y"), center):
                    self.assertAlmostEqual(action.params[axis], expected, delta=13)
                self.assertEqual(self.step(packet(8, start, receipt=applied("click"))).tool, "skip")
                self.assertEqual(self.step(packet(12, start)).tool, "click")

    def test_menu_is_required_for_a_click(self):
        for frame in range(4, 28, 4):
            self.assertEqual(self.step(packet(frame, "Click to start.")).tool, "skip")

    def test_reject_missing_failed_and_unrelated_receipts(self):
        for receipt in ({}, applied("skip"), applied(frame=4), {**applied(), "ok": False},
                        applied(error="lost"), applied(notice="failed"), applied(replaced={"tool": "drag"}),
                        applied(dropped=[{"code": "input_failed"}])):
            with self.subTest(receipt=receipt):
                self.player = Agent()
                self.step(packet(4, title="plain"))
                self.assertEqual(self.step(packet(8, receipt=receipt)).tool, "skip")
                self.assertEqual(self.step(packet(12, receipt=applied(frame=12))).tool, "skip")
                self.assertEqual(self.step(packet(80)).tool, "skip")

    def test_still_title_cannot_time_out_into_play(self):
        # The unchanged title itself has an otherwise playable pair of objects.
        receipt = None
        actions = []
        for frame in range(4, 124, 4):
            action = self.step(packet(frame, drag=True, receipt=receipt))
            actions.append(action.tool)
            receipt = applied(action.tool, frame + 4)
        self.assertEqual(set(actions), {"skip", "press_key"})
        self.assertLessEqual(actions.count("press_key"), 2)

    def test_bad_packets_and_no_prestart_history(self):
        self.start_key()
        stale = packet(12)
        stale.frames = packet(8).frames
        self.assertEqual(self.step(stale).tool, "skip")
        for frame, image in ((16, b""), (20, b"corrupt")):
            obs = packet(frame)
            obs.image = image
            obs.frames[-1] = (frame / 20, image)
            self.assertEqual(self.step(obs).tool, "skip")
        self.assertEqual(self.step(packet(24)).tool, "click")

    def test_held_or_pending_gesture_keeps_control(self):
        self.start_key(drag=True)
        for frame, fields in ((12, {"held": {"buttons": ["left"]}}), (16, {"program_left_s": .2}),
                              (20, {"program": [{"buttons": ["left"]}]})):
            obs = packet(frame, drag=True)
            for name, value in fields.items():
                setattr(obs, name, value)
            self.assertEqual(self.step(obs).tool, "skip")
        self.assertEqual(self.step(packet(24, drag=True)).tool, "drag")

    def test_returning_title_and_episode_reset_forget_last_drag(self):
        self.start_key(drag=True)
        self.assertEqual(self.step(packet(12, drag=True)).tool, "drag")
        self.assertEqual(self.step(packet(48, drag=True)).tool, "skip")
        self.assertEqual(self.step(packet(52, drag=True, title="plain")).tool, "press_key")
        self.assertEqual(self.step(packet(56, drag=True, receipt=applied(frame=56))).tool, "skip")
        self.assertEqual(self.step(packet(60, drag=True)).tool, "drag")
        self.start_key(drag=True)
        self.assertEqual(self.step(packet(12, drag=True)).tool, "drag")

    def test_ambiguous_or_restricted_instructions(self):
        for start in ("Press Space to start. Press Enter to begin.", "Do not click to start.",
                      "Press Space to start. Never shoot.", "Click Start only if ready.",
                      "Press Space to start. Click to start.", "Click to start. Right click only."):
            self.player = Agent()
            for frame in (4, 8, 12):
                obs = packet(frame, start, title="triangle" if frame == 4 else None)
                self.assertEqual(self.step(obs).tool, "skip", start)

    def test_guarded_key_waits_for_a_still_opening(self):
        start = "Space starts a new round."
        for frame in range(4, 20, 4):
            self.assertEqual(self.step(packet(frame, start, title="plain")).tool, "skip")
        self.assertEqual(self.step(packet(20, start, title="plain")).tool, "press_key")
        self.assertEqual(self.step(packet(24, start, receipt=applied(frame=24))).tool, "skip")
        self.assertEqual(self.step(packet(28, start)).tool, "click")

    def test_guarded_start_does_not_press_into_a_moving_scene(self):
        for frame in range(4, 40, 4):
            obs = packet(frame, "Space starts a new round.")
            self.assertEqual(self.step(obs).tool, "skip")

    def test_delayed_receipt_with_a_mixed_camera_packet(self):
        self.step(packet(4, title="plain"))
        obs = packet(12, receipt=applied(frame=12))
        self.assertEqual(self.step(obs).tool, "skip")
        late = packet(16)
        late.frames = obs.frames[:-1] + late.frames[-2:]
        self.assertEqual(self.step(late).tool, "skip")
        self.assertEqual(self.step(packet(20)).tool, "click")

    def test_change_of_instructions_requires_a_new_start(self):
        self.start_key()
        self.assertEqual(self.step(packet(12)).tool, "click")
        self.assertEqual(self.step(packet(16, "Click to start.")).tool, "skip")
        self.assertEqual(self.step(packet(20, "Click to start.", title="triangle")).tool, "click")
