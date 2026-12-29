"""Check player identification and resets against colored and decorated pavement."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


def camera(*actors, paint="#e6bf83", shift=0):
    """Render a striped sidewalk and four traffic lanes in a JPEG observation."""
    image = Image.new("RGB", (360, 288), "#353954")
    pen = ImageDraw.Draw(image)
    pen.rectangle((0, 0, 359, 47), paint)
    for x in range(0, 360, 43):
        pen.line((x, 0, x, 47), "#b59166", width=2)
    pen.rectangle((0, 11, 359, 15), "#fab822")
    for row in range(1, 5):
        y = row * 48 + 24
        pen.rectangle((44 + shift, y - 12, 110 + shift, y + 12), "#bd4756")
    for row, x, fill in actors:
        y = row * 48 + 24
        pen.ellipse((x - 12, y - 12, x + 12, y + 12), fill, outline="#482528", width=2)
        pen.line((x - 3, y, x + 3, y), "#433941", width=3)
    jpeg = BytesIO()
    image.save(jpeg, format="JPEG", quality=87)
    return road_picture(jpeg.getvalue(), image.size, "ArrowDown")


class Marker(unittest.TestCase):
    def test_decorated_sidewalk(self):
        for x in (123, 212, 279):
            with self.subTest(x=x):
                pieces = road_pieces(camera((0, x, "#ffdf12")), 24, 48, "yellow")
                self.assertEqual(len(pieces), 1)
                self.assertAlmostEqual(pieces[0][0], x, delta=2)

    def test_low_saturation(self):
        for color, fill, paint in (("pink", "#f2bacf", "#963963"),
                                   ("white", "#fcfcfc", "#b9b9bc")):
            with self.subTest(color=color):
                picture = camera((0, 176, fill), paint=paint)
                pieces = road_pieces(picture, 24, 48, color)
                self.assertEqual(len(pieces), 1)
                self.assertAlmostEqual(pieces[0][0], 176, delta=2)

    def test_paint_only_or_wrong_color(self):
        for picture in (camera(), camera((0, 187, "#2892dd")), camera((0, 187, "#dddde0"))):
            self.assertEqual(road_pieces(picture, 24, 48, "yellow"), [])

    def test_multiple_characters(self):
        for second in ("#ffdf12", "#fffac7"):
            actors = ((0, 149, "#ffdf12"), (0, 258, second))
            now = camera(*actors)
            self.assertEqual(len(road_pieces(now, 24, 48, "yellow")), 2)
            player = RoadCrossing("ArrowDown", "yellow")
            self.assertFalse(player.calibrate(camera(*actors, shift=-6), now))

    def test_disagreement_across_samples(self):
        player = RoadCrossing("ArrowDown", "yellow")
        before = camera((0, 155, "#ffdf12"), shift=-6)
        self.assertFalse(player.calibrate(before, camera((0, 245, "#ffdf12"))))

    def test_landing_and_reset(self):
        actor = (0, 207, "#ffdf12")
        landing = (1, 207, "#ffdf12")
        player = RoadCrossing("ArrowDown", "yellow")
        self.assertTrue(player.calibrate(camera(actor, shift=-6), camera(actor)))
        player.pending = (4, None, .2)
        for state in ((), (actor, landing), ((1, 246, "#ffdf12"),)):
            self.assertFalse(player.locate(camera(*state)))
            self.assertIsNotNone(player.pending)
        self.assertTrue(player.locate(camera(landing)))
        self.assertEqual(player.row, 1)
        self.assertTrue(player.locate(camera(actor)))
        self.assertEqual(player.row, 0)
        self.assertIsNone(player.entered)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from moving_lanes import RoadCrossing, road_picture, road_pieces

    result = unittest.main(argv=["marker"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 6 and not result.skipped
    if passed:
        pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
                for name in ("agent.py", "moving_lanes.py")}
        with args.output.open("x") as stream:
            print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
    sys.exit(0 if passed else 1)
