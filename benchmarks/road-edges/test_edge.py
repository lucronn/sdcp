"""Regression checks for dashed borders, ambiguity and narrow landing views."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


def camera(*positions, border=1, row=0, shift=0, size=40, width=640):
    image = Image.new("RGB", (width, size * 6), "#374056")
    pen = ImageDraw.Draw(image)
    pen.rectangle((0, 0, width - 1, size - 1), "#b66a64")
    for lane in range(1, 5):
        y = lane * size
        pen.rectangle((50 + shift, y + 9, 138 + shift, y + size - 9), "#c23f4f")
    for x in range(0, width, 32):
        y = size - 5 if border else 2
        pen.rectangle((x, y, x + 14, y + 3), "#ffe045")
    for x in positions:
        middle = size * row + size // 2
        pen.ellipse((x - 12, middle - 14, x + 12, middle + 14), fill="#ffeb21", outline="#342323")
    data = BytesIO()
    image.save(data, format="JPEG", quality=92)
    return road_picture(data.getvalue(), image.size, "ArrowDown")


class Edge(unittest.TestCase):
    def test_marker_touches_repeated_paint(self):
        for x in (96, 160, 320, 480):
            for edge in (0, 1):
                with self.subTest(x=x, edge=edge):
                    pieces = road_pieces(camera(x, border=edge), 20, 40, "yellow")
                    self.assertEqual(len(pieces), 1)
                    self.assertAlmostEqual(pieces[0][0], x, delta=2)

    def test_stripes_alone_are_not_players(self):
        for edge in (0, 1):
            self.assertEqual(road_pieces(camera(border=edge), 20, 40, "yellow"), [])

    def test_ambiguous_position(self):
        actors = (160, 320)
        self.assertEqual(len(road_pieces(camera(*actors), 20, 40, "yellow")), 2)
        player = RoadCrossing("ArrowDown", "yellow")
        self.assertFalse(player.calibrate(camera(*actors, shift=-6), camera(*actors)))

    def test_marker_must_agree_across_pictures(self):
        player = RoadCrossing("ArrowDown", "yellow")
        self.assertFalse(player.calibrate(camera(160, shift=-6), camera(192)))

    def test_mirror_and_rescale(self):
        for size in (36, 52):
            picture = camera(192, size=size, width=440)[:, ::-1]
            pieces = road_pieces(picture, size / 2, size, "yellow")
            self.assertEqual(len(pieces), 1)
            self.assertAlmostEqual(pieces[0][0], 247, delta=2)

    def test_landing_and_reset(self):
        player = RoadCrossing("ArrowDown", "yellow")
        self.assertTrue(player.calibrate(camera(320, shift=-6), camera(320)))
        player.pending = (4, None, .2)
        self.assertTrue(player.locate(camera(320, row=1)))
        self.assertEqual(player.row, 1)
        self.assertTrue(player.locate(camera(320)))
        self.assertEqual(player.row, 0)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from moving_lanes import RoadCrossing, road_picture, road_pieces

    result = unittest.main(argv=["edge"], verbosity=2, exit=False).result
    passed = result.wasSuccessful() and result.testsRun == 6 and not result.skipped
    if passed:
        pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
                for name in ("agent.py", "moving_lanes.py")}
        with args.output.open("x") as stream:
            print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
    sys.exit(0 if passed else 1)
