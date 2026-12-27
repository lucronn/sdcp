"""Guard vertical lead corrections at clock, visibility and restart boundaries."""
from concurrent.futures import Future
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from agent import Agent, Choice, flight_turn_offset


class FlightTurn(TestCase):
    def setUp(self):
        self.track = (16, .8, (850., 428.), (835., 409.))
        self.earlier = (820., 393.)
        self.current = (805., 380.)
        self.obs = SimpleNamespace(
            frame=20, elapsed_s=1., image=b"now", info={"width":1600, "height":1000, "fps":20, "grid_frames":4},
            frames=[(.9, b"previous"), (.95, b"middle"), (1., b"now")],
            last_action={"ok": True, "tool": "sequence", "frame": 20}, held={})
        self.player = Agent()

    def shift(self):
        return flight_turn_offset(self.track, self.obs, self.earlier, self.current)

    def test_turning_ship(self):
        self.assertEqual(self.shift(), 61)
        self.track = 16, .8, (850., 332.), (835., 351.)
        self.earlier = (820., 367.)
        self.assertEqual(self.shift(), -61)

    def test_foreign_target_and_uncertain_velocity(self):
        for point in ((768., 380.), (805., 369.), (805., 374.), (805., 390.), (805., 444.)):
            with self.subTest(point=point):
                self.current = point
                self.assertEqual(self.shift(), 0)
        self.current = (805., 380.)
        self.track = 16, .8, (850., 436.), (835., 417.)
        self.assertEqual(self.shift(), 0)
        self.track = None
        self.assertEqual(self.shift(), 0)

    def test_interrupted_clock_and_input(self):
        for field, value in (("frame", 21), ("elapsed_s", 1.01)):
            with patch.object(self.obs, field, value):
                self.assertEqual(self.shift(), 0)
        for key, value in (("ok", False), ("frame", 16), ("tool", "click"), ("dropped", ["x"]), ("notice", "late")):
            with patch.dict(self.obs.last_action, {key: value}):
                self.assertEqual(self.shift(), 0)

    def sequence(self, prior):
        decoded = Future()
        decoded.set_result((Image.new("RGB", (200, 125)), (1600, 1000)))
        with patch("agent.previous_sprite", return_value=(820, 396)), patch("agent.cockpit_center", return_value=self.earlier):
            return self.player.pointer_positions(self.obs, (804, 380), cockpit=self.current, decoded=decoded, track=prior)

    def test_only_the_vertical_long_lead_changes(self):
        self.player.last_ship = (15., 30.)
        baseline = self.sequence(None)
        self.assertEqual(self.sequence(self.track), [(x, y+61) for x, y in baseline])
        self.assertEqual(self.player.flight_motion, (20, 1., self.earlier, self.current))
        for ship in ((60., 45.), (90., 45.)):
            self.player.last_ship = ship
            self.assertEqual(self.sequence(self.track), self.sequence(None))

    def test_bad_read_and_reset_discard_state(self):
        self.player.flight_motion = self.track
        self.player.reset_flight()
        self.assertIsNone(self.player.flight_motion)
        self.player.flight_motion = self.track
        with patch.object(self.player, "choose", return_value=Choice("no visible target")):
            self.player.step(self.obs, [])
        self.assertIsNone(self.player.flight_motion)
