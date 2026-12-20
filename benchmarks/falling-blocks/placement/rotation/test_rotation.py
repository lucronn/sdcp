"""Exercise the shipped controller on the bar that received two rotation requests."""

import json
import subprocess
import sys
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "growing-trail"))
from measure_trail import contents


class RotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        path = Path(temp.name) / "falling_blocks.py"
        path.write_bytes((HERE.parent / path.name).read_bytes())
        subprocess.run(
            ["patch", "-p1", "-i", str(HERE / "rotation.patch")],
            cwd=path.parent,
            stdout=subprocess.DEVNULL,
            check=True,
        )
        spec = spec_from_file_location("rotation_under_test", path)
        cls.module = module_from_spec(spec)
        sys.modules[spec.name] = cls.module
        spec.loader.exec_module(cls.module)
        cls.files = contents(HERE.parent / "endurance/trial-long.tar.xz")
        cls.turns = {
            t["frame"]: t
            for t in map(json.loads, cls.files["turns.jsonl"].splitlines())
        }

    def observation(self, frame, *, image_frame=None, receipt=None):
        row = self.turns[frame]
        photo = self.turns[image_frame or frame]["image_sha256"]
        return SimpleNamespace(
            frame=frame,
            elapsed_s=frame / 20,
            info={"grid_frames": 4},
            image=self.files["pictures/" + photo + ".jpg"],
            last_action=row["previous"] if receipt is None else receipt,
        )

    def player(self):
        return self.module.BlockPlayer(
            ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown")
        )

    def test_horizontal_bar_descends_while_first_rotation_is_pending(self):
        player = self.player()
        up = ("press_key", {"key": "ArrowUp"})
        self.assertEqual(player.decide(self.observation(8212)), up)
        self.assertEqual(player.decide(self.observation(8216)), ("skip", {}))
        # The later original picture also showed a horizontal bar. If the turn is
        # still outstanding after that single wait, the player can request it anew.
        self.assertEqual(
            player.decide(self.observation(8220, image_frame=8224, receipt={})), up
        )

    def test_failed_stale_or_replaced_receipt_does_not_hold_the_next_turn(self):
        recorded = self.turns[8216]["previous"]
        for changes in (
            {"ok": False},
            {"frame": 8212},
            {"dropped": True},
            {"replaced": True},
            {"run_frame": 8209},
        ):
            with self.subTest(changes=changes):
                player = self.player()
                player.decide(self.observation(8212))
                self.assertEqual(
                    player.decide(self.observation(8216, receipt=recorded | changes)),
                    ("press_key", {"key": "ArrowUp"}),
                )

    def test_vertical_picture_immediately_allows_horizontal_motion(self):
        player = self.player()
        player.decide(self.observation(8212))
        self.assertEqual(
            player.decide(self.observation(8216, image_frame=8220)),
            ("press_key", {"key": "ArrowLeft"}),
        )

    def test_new_episode_can_request_the_same_rotation_on_its_first_picture(self):
        player = self.player()
        up = ("press_key", {"key": "ArrowUp"})
        self.assertEqual(player.decide(self.observation(8212)), up)
        first = self.observation(8216, image_frame=8212)
        first.elapsed_s = 0.2
        self.assertEqual(player.decide(first), up)

    def test_changed_decision_cadence_does_not_hold_the_next_request(self):
        player = self.player()
        player.decide(self.observation(8212))
        observation = self.observation(8216)
        observation.info["grid_frames"] = 8
        self.assertEqual(player.decide(observation), ("press_key", {"key": "ArrowUp"}))


if __name__ == "__main__":
    unittest.main()
