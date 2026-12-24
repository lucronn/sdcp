from io import BytesIO
from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw
from agent import component_boxes
from flash_sequence import AddedLightSequence, WAIT


def board(lit=(), count=4):
    picture = Image.new("RGB", (240, 240), "white")
    painter = ImageDraw.Draw(picture)
    for i, color in enumerate(("teal", "orange", "orchid", "coral", "red")[:count]):
        x, y = ((10, 20), (10, 130), (145, 20), (145, 130), (83, 80))[i]
        painter.rectangle((x, y, x + 54, y + 54), fill="white" if i in lit else color)
    stream = BytesIO()
    picture.save(stream, format="JPEG")
    return stream.getvalue()


class AddedLightTests(unittest.TestCase):
    def setUp(self):
        self.player = AddedLightSequence("Enter", component_boxes)
        self.tick = 0

    def reply(self, pictures, receipt=None):
        first = self.tick + 1
        self.tick += len(pictures)
        return self.player.decide(SimpleNamespace(
            frame=self.tick, elapsed_s=self.tick / 20, last_action=receipt,
            frames=[(t / 20, jpeg) for t, jpeg in enumerate(pictures, first)],
            info=dict(fps=20, width=240, height=240)))

    def receipt(self, tool):
        return dict(tool=tool, ok=True, run_frame=self.tick + 1)

    def start(self):
        self.assertEqual(self.reply([board(), board()]), ("press_key", {"key": "Enter"}))

    def first(self):
        self.start()
        action = self.reply([board((0,)), board()], self.receipt("press_key"))
        self.assertEqual(action[0], "click")
        return action

    def test_repeated_pad_requires_separate_cue_and_two_confirmed_replies(self):
        first = self.first()
        self.assertEqual(self.reply([board((0,)), board()], self.receipt("click")), WAIT)
        self.assertEqual(self.reply([board((0,)), board()]), first)
        self.assertEqual(self.reply([board((0,)), board()], self.receipt("click")), first)
        self.assertEqual(self.reply([board((0,)), board()], self.receipt("click")), WAIT)
        self.assertEqual(self.player.sequence, [0, 0])

    def test_ambiguous_board_does_not_start(self):
        for count in (3, 5):
            self.setUp()
            self.assertEqual(self.reply([board(count=count)] * 4), WAIT)

    def test_rejected_missing_or_stale_ack_withholds_click(self):
        for ack in ({}, dict(tool="press_key", ok=False, run_frame=3),
                    dict(tool="press_key", ok=True, run_frame=2),
                    dict(tool="press_key", ok=True, run_frame=5),
                    dict(tool="click", ok=True, run_frame=3)):
            self.setUp()
            self.start()
            self.assertEqual(self.reply([board((0,)), board()], ack), WAIT)
            self.assertEqual(self.player.phase, "stopped")

    def test_conflicting_flash_or_wrong_echo_withholds_click(self):
        self.start()
        self.assertEqual(self.reply([board((0, 1)), board()], self.receipt("press_key")), WAIT)
        self.assertEqual(self.player.phase, "stopped")
        self.setUp()
        self.first()
        self.assertEqual(self.reply([board((1,)), board()], self.receipt("click")), WAIT)
        self.assertEqual(self.player.phase, "stopped")

    def test_skip_in_delivered_frames_stops_sequence(self):
        self.start()
        self.tick += 1
        self.assertEqual(self.reply([board((0,)), board()], self.receipt("press_key")), WAIT)
        self.assertEqual(self.player.phase, "stopped")
