"""Exercise the reserve at its exact pixel boundary and through the ordinary race reader."""

import sys
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

if __name__ == "__main__":
    runtime, kit, pictures = map(Path, sys.argv[1:4])
    sys.path[:0] = [str(runtime.resolve()), str(kit.resolve())]
    sys.argv[1:] = []
else:
    pictures = (
        Path(__file__).resolve().parents[1] / "racing-health/races/full/variant/opening"
    )

import agent


class ReserveTest(unittest.TestCase):
    def test_confirmed_fill_has_a_grid_and_an_expiry(self):
        m = agent.RaceScroll()

        def read(frame, pixels, cadence=4):
            player = None if pixels is None else (128, 220, pixels / 143)
            return m.confirm_steady_reserve(player, frame, cadence)

        self.assertFalse(read(4, 131))
        self.assertFalse(read(8, 132))
        self.assertTrue(read(12, 132))
        self.assertFalse(read(16, 133))
        self.assertTrue(read(20, 133))
        self.assertFalse(read(28, 133))
        self.assertFalse(read(32, 133, 2))
        self.assertTrue(read(34, 133, 2))
        self.assertFalse(read(36, None, 2))
        self.assertFalse(read(38, 133, 2))
        self.assertFalse(read(40, 143, 2))
        self.assertFalse(read(42, 132, 2))
        m.reset()
        self.assertFalse(read(44, 132, 2))
        self.assertFalse(read(46, float("nan"), 2))

    def test_real_pictures_reach_both_planners_and_clear_at_the_menu(self):
        m = agent.RaceScroll()
        blank = BytesIO()
        Image.new("RGB", (640, 640), "white").save(blank, "JPEG")

        def observe(frame, picture):
            data = (
                (pictures / f"{picture:05d}.jpg").read_bytes()
                if picture is not None
                else blank.getvalue()
            )
            obs = SimpleNamespace(
                frame=frame, image=data, info={"grid_frames": 4}, program=[], frames=[]
            )
            return agent.race_action(obs, m)

        with (
            patch.object(agent, "track_course", return_value=()) as main,
            patch.object(agent, "track_route", return_value=(0, 0, 0, 0)) as fallback,
        ):
            for frame, pic, expected in (
                (148, 148, (15, 14)),
                (152, 152, (0.75, 0.75)),
                (156, 156, (0.75, 0.75)),
            ):
                observe(frame, pic)
                self.assertEqual(
                    (
                        main.call_args.kwargs["hit_cost"],
                        fallback.call_args.kwargs["hit_cost"],
                    ),
                    expected,
                )
            self.assertEqual(observe(160, 4).tool, "press_key")
            observe(164, 148)
            self.assertEqual(main.call_args.kwargs["hit_cost"], 15)
            observe(168, 152)
            self.assertEqual(main.call_args.kwargs["hit_cost"], 0.75)
            self.assertEqual(observe(172, None).tool, "skip")
            observe(176, 156)
            self.assertEqual(main.call_args.kwargs["hit_cost"], 15)


if __name__ == "__main__":
    unittest.main()
