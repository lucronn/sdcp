from types import SimpleNamespace
import unittest

from PIL import Image, ImageDraw

from agent import component_boxes
from thrust_flight import ThrustFlight, FlightView, aim_height, flight_view, thrust_key


class ThrustControllerTests(unittest.TestCase):
    def test_release_must_correspond_to_the_upward_binding(self):
        goal = "Pilot the aircraft through gates."
        for phrase, expected in (
            ("hold space to climb and release it to descend", "Space"),
            ("hold w for upward thrust. release w to fall", "w"),
            ("hold w for upward thrust. release x to fall", None),
            ("never hold w to climb. release w to fall", None),
            ("press space to jump. release space to fall", None),
        ):
            with self.subTest(phrase=phrase):
                self.assertEqual(thrust_key(phrase, goal), expected)
        self.assertIsNone(
            thrust_key("hold w to climb. release w to fall", "Drive to the finish.")
        )

    def test_missing_aircraft_does_not_engage_the_documented_key(self):
        im = Image.new("RGB", (320, 240), "#131c26")
        self.assertIsNone(flight_view(im, component_boxes))

    def test_observed_opening_changes_the_held_key(self):
        def scene(y):
            im = Image.new("RGB", (320, 240), "#101010")
            pen = ImageDraw.Draw(im)
            pen.rectangle((60, 20, 270, 239), fill="#313845")
            pen.rectangle((180, 20, 193, 70), fill="#10e7c9")
            pen.rectangle((180, 151, 193, 239), fill="#10e7c9")
            pen.rectangle((110, y, 122, y + 8), fill="#e17719")
            return im

        pilot = ThrustFlight("w")

        def action(t, height, keys):
            obs = SimpleNamespace(elapsed_s=t, held={"keys": keys})
            return pilot.decide(scene(height), obs, component_boxes)

        self.assertEqual(action(0.2, 130, []), ("skip", {}))
        self.assertEqual(action(0.4, 135, []), ("key_down", {"key": "w"}))
        self.assertEqual(action(0.6, 95, ["w"]), ("key_up", {"key": "w"}))


class GapApproachTests(unittest.TestCase):
    def test_current_rim_limits_the_approach_to_the_next_opening(self):
        craft = (100, 82, 112, 92)
        first = (108, 126, 65, 125)
        lower = (218, 234, 158, 218)
        upper = (218, 234, 30, 72)
        self.assertEqual(aim_height(FlightView(craft, (first,), 100)), 95)
        self.assertEqual(aim_height(FlightView(craft, (first, lower), 100)), 113)
        self.assertEqual(aim_height(FlightView(craft, (first, upper), 100)), 77)
