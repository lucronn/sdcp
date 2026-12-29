"""Recover moving lane silhouettes and the complete playable row set below a header."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


def course(x, *, actor=True, mirror=False):
    image = Image.new("RGB", (360, 220), "#89e0ef")
    draw = ImageDraw.Draw(image)
    # A view of water above the track. The rail has the same brightness as the sky.
    for col in range(0, image.width, 30):
        draw.rectangle((col, 113 + col % 9, col + 29, 168), "#196d85")
    draw.rectangle((0, 171, 359, 219), "#824430")
    if actor:
        draw.rectangle((49, 137, 63, 168), "#ffcc00")
    draw.rectangle((x, 153, x + 13, 168), "#ef4120")
    return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if mirror else image


def jumps(positions, **options):
    player = Runner("Space")
    programs = []
    for frame, x in enumerate(positions, 1):
        obs = Observation(frame=frame * 4, elapsed_s=frame / 5, image=b"", info=dict(fps=20, grid_frames=4))
        tool, args = player.decide(course(x, **options), obs)
        if tool != "skip":
            programs.append((tool, args))
    return programs


def rack(*, painted=False, incomplete=False):
    image = Image.new("RGB", (480, 356), "#202037")
    draw = ImageDraw.Draw(image)
    # The header shares the edge spacing of the six playable rows.
    for k in range(8):
        draw.line((60 + 44*k, 20, 60 + 44*k, 328), "white", width=2)
        draw.line((60, 20 + 44*k, 368, 20 + 44*k), "white", width=2)
    for row in range(6):
        for column in range(7):
            if incomplete and (column, row) == (5, 2):
                continue
            drawn = painted and (column, row) == (3, 5)
            draw.circle((82 + column*44, 86 + row*44), 16, "#cc493e" if drawn else "#718db1")
    return image


def play(player, image):
    obs = Observation(elapsed_s=.6, image=b"", info=dict(width=image.width, height=image.height))
    return player.decide(obs, lambda *_: image, square_faces)


class Lanes(unittest.TestCase):
    def test_connected_skyline(self):
        for mirror in (False, True):
            programs = jumps((188, 165, 142, 119, 96, 73), mirror=mirror)
            self.assertEqual(len(programs), 1)
            self.assertEqual(programs[0][0], "sequence")
            self.assertEqual(programs[0][1]["steps"][-2]["keys"], ["Space"])

    def test_approach_requires_actor_and_motion(self):
        self.assertFalse(jumps((190, 167, 144, 121, 98), actor=False))
        self.assertFalse(jumps((90, 90, 90, 90, 90)))
        self.assertFalse(jumps((91, 113, 135, 157, 179)))

    def test_header_is_outside_board(self):
        scene = rack()
        player = ColumnGame()
        action, args = play(player, scene)
        self.assertEqual(action, "click")
        self.assertAlmostEqual(args["x"], 214, delta=2)
        self.assertAlmostEqual(args["y"], 306, delta=2)
        self.assertEqual(play(player, scene), ("skip", {}))

    def test_reject_partial_or_occupied_rack(self):
        for scene in (rack(painted=True), rack(incomplete=True)):
            self.assertEqual(play(ColumnGame(), scene), ("skip", {}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("modules", "kit", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    from agent import Runner, square_faces
    from column_game import ColumnGame
    from gga.protocol import Observation

    result = unittest.main(argv=["lanes"], verbosity=2, exit=False).result
    if not result.wasSuccessful() or result.testsRun != 4 or result.skipped:
        sys.exit(1)
    pins = {name: sha256((args.modules / name).read_bytes()).hexdigest()
            for name in ("agent.py", "column_game.py")}
    with args.output.open("x") as stream:
        print(json.dumps(dict(modules=pins, tests=result.testsRun, passed=True), indent=2), file=stream)
