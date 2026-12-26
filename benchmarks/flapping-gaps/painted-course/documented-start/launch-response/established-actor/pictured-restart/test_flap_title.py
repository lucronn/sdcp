import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

from flap_flight import FlightTitle


class FlightTitleTests(unittest.TestCase):
    def setUp(self):
        self.flight = Image.new("RGB", (320, 240), "#85bad1")
        self.title = self.flight.copy()
        draw = ImageDraw.Draw(self.title)
        for x in range(60, 245, 16):
            draw.rectangle((x, 55, x+8, 78), fill="black")
        self.pictures = {b"opening": self.title, b"flight": self.flight}
        self.resize = lambda key, width: self.pictures[key]
        self.ok = {"tool": "press_key", "ok": True, "run_frame": 5}
        self.marker = FlightTitle.capture(self.packet(4), 4, 20, self.title, self.resize)

    def packet(self, frame, previous=b"opening", receipt=None):
        return SimpleNamespace(frames=[((frame-1)/20, previous)],
                               info={"width": 800, "height": 600}, last_action=receipt)

    def seen(self, frame, image, *, previous=b"flight", gate=False, receipt=None):
        return self.marker.returned(self.packet(frame, previous, receipt), frame, 4, 20,
                                    image, self.resize, gate)

    def qualify(self):
        self.assertFalse(self.seen(8, self.title, receipt=self.ok))
        self.assertFalse(self.seen(12, self.flight, gate=True))
        self.assertFalse(self.seen(16, self.flight, gate=True))

    def test_two_returning_pictures_after_the_opening_disappears(self):
        self.qualify()
        self.assertFalse(self.seen(20, self.title))
        self.assertFalse(self.seen(24, self.flight, previous=b"opening"))
        self.assertTrue(self.seen(28, self.title, previous=b"opening"))
        self.assertFalse(self.seen(32, self.title, previous=b"opening", gate=True))

    def test_missing_frame_and_changed_view_cannot_supply_a_match(self):
        self.qualify()
        p = self.packet(20)
        p.frames = [(17/20, b"opening")]
        self.assertFalse(self.marker.returned(p, 20, 4, 20, self.title, self.resize, False))
        p = self.packet(24)
        p.info["width"] = 900
        self.assertFalse(self.marker.returned(p, 24, 4, 20, self.title, self.resize, False))
        self.assertFalse(self.seen(28, self.title, previous=b"opening"))

    def test_stale_or_failed_start_receipt_does_not_teach_a_title(self):
        for receipt in (None, {**self.ok, "run_frame": 2}, {**self.ok, "ok": False},
                        {**self.ok, "tool": "skip"}):
            with self.subTest(receipt=receipt):
                self.marker = FlightTitle.capture(self.packet(4), 4, 20, self.title, self.resize)
                self.assertFalse(self.seen(8, self.title, receipt=receipt))
                self.assertFalse(self.seen(12, self.flight, gate=True))
                self.assertFalse(self.seen(16, self.flight, gate=True))
                self.assertFalse(self.seen(20, self.title, previous=b"opening"))

    def test_persistent_artwork_is_not_an_opening(self):
        self.assertFalse(self.seen(8, self.title, receipt=self.ok))
        self.assertFalse(self.seen(12, self.title, gate=True))
        self.assertFalse(self.seen(16, self.title, gate=True))
        self.assertFalse(self.seen(20, self.title, previous=b"opening"))
