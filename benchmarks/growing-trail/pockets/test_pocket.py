"""Exercise the room check on the frozen source used by the practice notebook."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import early_module


class PocketTests(unittest.TestCase):
    study = HERE
    extra_patches = ()

    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        source = early_module(folder.name)
        for delta in (
            HERE.parent / "long-games/steer-when-blocked.patch",
            HERE / "room-for-the-body.patch",
            *cls.extra_patches,
        ):
            subprocess.run(
                ["patch", "-p1", "-i", str(delta)],
                cwd=folder.name,
                check=True,
                stdout=subprocess.DEVNULL,
            )
        assert (
            sha256(source.read_bytes()).hexdigest()
            == json.loads((cls.study / "identity.json").read_bytes())["module"]
        )
        spec = importlib.util.spec_from_file_location(
            "test_source_" + cls.study.name, source
        )
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        cls.addClassCleanup(sys.modules.pop, spec.name)
        spec.loader.exec_module(mod)
        cls.module = mod

    def test_leaves_one_square_food_branch_for_open_alternative(self):
        start = (3, 2)
        occupied = {start, (4, 1), (5, 2), (4, 3), (3, 3)}
        self.assertEqual(
            self.module.avoid_small_region(start, 1, 0, occupied, (7, 7), False, 4), 2
        )

    def test_keeps_a_route_that_will_fit(self):
        occupied = {(3, 2), (4, 1), (5, 2), (4, 3), (3, 3)}
        self.assertEqual(
            self.module.avoid_small_region((3, 2), 1, 0, occupied, (7, 7), False, 1), 0
        )

    def test_never_turns_back_when_every_alternative_is_too_small(self):
        start = (1, 1)
        occupied = {(x, y) for x in range(4) for y in range(4)} - {
            (2, 1),
            (1, 0),
            (0, 0),
            (0, 1),
        }
        self.assertEqual(
            self.module.avoid_small_region(start, 1, 0, occupied, (4, 4), False, 4), 0
        )

    def test_wrap_can_join_otherwise_separate_space(self):
        start = (2, 2)
        occupied = {(x, y) for x in range(4) for y in range(4)} - {
            (3, 2),
            (0, 2),
            (0, 1),
            (1, 2),
            (1, 1),
        }
        self.assertEqual(
            self.module.avoid_small_region(start, 1, 0, occupied, (4, 4), True, 3), 0
        )


if __name__ == "__main__":
    unittest.main()
