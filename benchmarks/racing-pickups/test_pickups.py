"""Check the entrant on real pictures, thin streaks, adjacent squares and both planners."""

import argparse
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import optics
from PIL import Image, ImageDraw


class PickupBodies(unittest.TestCase):
    def test_archive(self):
        for r in optics.observations():
            with self.subTest(frame=r["frame"]):
                jpeg = (
                    optics.SOURCE / "opening" / f"{r['frame']:05d}.jpg"
                ).read_bytes()
                # Use the entrant's complete reader, including its native JPEG path.
                colors = agent.race_colors(agent.track_image(jpeg))
                car = agent.track_player(colors.car, colors.filled)
                mask = agent.racing_pickup_bodies(colors.pickups, car)
                self.assertEqual(sha256(mask.tobytes()).hexdigest(), r["whole_mask"])

    def test_neighbors_edges_and_car(self):
        for size in ((4, 7), (6, 4), (32, 32)):
            field = Image.new("L", size)
            ink = ImageDraw.Draw(field)
            ink.rectangle((0, 0, 3, 17), fill=255)
            ink.rectangle((5, 5, 9, 9), fill=255)
            ink.rectangle((10, 6, 15, 12), fill=255)
            ink.line((1, 21, 30, 21), fill=255, width=1)
            ink.rectangle((23, 25, 29, 31), fill=255)
            raw = field.copy()
            car = (27, 28, 0.7)
            raw.paste(0, (19, 20, 36, 37))
            before = field.tobytes()
            got = agent.racing_pickup_bodies(field, car)
            self.assertEqual(got.tobytes(), optics.solid_pixels(raw).tobytes())
            self.assertEqual(field.tobytes(), before)
            if size == (32, 32):
                self.assertEqual(got.getpixel((8, 6)), 255)
                self.assertEqual(got.getpixel((13, 9)), 255)
                self.assertEqual(got.getpixel((0, 8)), 0)
                self.assertEqual(got.getpixel((27, 28)), 0)
                self.assertEqual(got.getpixel((11, 21)), 0)

    def test_complete_action_reaches_both_planners(self):
        jpeg = (optics.SOURCE / "opening/00156.jpg").read_bytes()
        obs = SimpleNamespace(
            image=jpeg,
            frame=156,
            info={"grid_frames": 4, "fps": 20},
            program=[],
            frames=[],
        )
        with patch.object(
            agent, "racing_pickup_bodies", wraps=agent.racing_pickup_bodies
        ) as measure:
            agent.race_action(obs)
            self.assertEqual(measure.call_count, 1)
        # The archived car in this picture has 132/143 fill. In the fallback,
        # healing first becomes relevant below .85.
        with (
            patch.object(agent, "track_course", return_value=()),
            patch.object(agent, "track_player", return_value=(134, 220, 0.7)),
            patch.object(
                agent, "racing_pickup_bodies", wraps=agent.racing_pickup_bodies
            ) as measure,
        ):
            agent.race_action(obs)
            self.assertEqual(measure.call_count, 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("official", type=Path)
    args = parser.parse_args()
    sys.path[:0] = [str(args.runtime.resolve()), str(args.official.resolve())]
    import agent

    unittest.main(argv=[__file__])
