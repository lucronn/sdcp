"""Test the actual patch on the recorded forks and reset its evidence on ambiguous motion."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pockets"))
import test_pocket
from observed_openings import KEYS, Pictures, contents


class VacatedTests(test_pocket.PocketTests):
    study = HERE
    extra_patches = (HERE / "respect-emptied-cell.patch",)

    def test_eight_measured_forks(self):
        settings = json.loads((HERE / "protocol.json").read_bytes())["settings"]
        for name, openings in json.loads((HERE / "openings.json").read_bytes()).items():
            source = contents(HERE.parent / "pockets" / f"ten-{name}.tar.xz")
            pictures = Pictures(source, settings[name]["viewport"])
            for event in openings:
                with self.subTest(board=name, seconds=event["seconds"]):
                    occupied, _ = pictures.pose(event["frame"])
                    start = tuple(event["committed"])
                    intended = event["options"]["intended"]
                    selected = event["options"]["selected"]
                    released = tuple(event["vacated"]) if event["vacated"] else None
                    result = self.module.avoid_small_region(
                        start,
                        event["heading"],
                        KEYS.index(intended["key"]),
                        occupied | {start},
                        (25, 25),
                        True,
                        len(occupied),
                        released,
                    )
                    expected = intended if intended["includes_vacated"] else selected
                    self.assertEqual(KEYS[result], expected["key"])

    def test_single_movement_growth_and_loss_of_view(self):
        player = self.module.TrailPlayer(KEYS, False)
        grid = player.grid = Mock()
        grid.valid.return_value = True
        grid.xs = grid.ys = range(10)
        player.body = {(0, 1), (1, 1), (2, 1)}
        player.head, player.heading = (2, 1), 0
        grid.read.side_effect = [
            ({(1, 1), (2, 1), (3, 1)}, (4, 1)),
            ({(1, 1), (2, 1), (3, 1), (4, 1)}, None),
            None,
        ]
        player.observe(None, None, 0.2)
        self.assertEqual(player.vacated, (0, 1))
        player.observe(None, None, 0.4)
        self.assertIsNone(player.vacated)
        player.vacated = (0, 1)
        player.observe(None, None, 0.6)
        self.assertIsNone(player.vacated)


if __name__ == "__main__":
    unittest.main()
