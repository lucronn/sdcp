"""Exercise the movement count independently of board calibration and scoring."""

from types import SimpleNamespace
import unittest

from falling_blocks import HorizontalRun, Rotation


def next_run(prior, frame, column, *, target=2, key="ArrowLeft", row=3,
             shape=((0, 0),), pile=frozenset(), updates=None):
    obs = SimpleNamespace(
        frame=frame, info={"grid_frames": 4}, held={"keys": [key], "buttons": []},
        last_action={"frame": frame, "tool": "press_key", "ok": True,
                     "run_frame": frame - 3, "received_frame": frame - 3},
    )
    for field, changes in (updates or {}).items():
        getattr(obs, field).update(changes)
    return HorizontalRun.next_press(prior, obs, Rotation(frame, shape, column, row, pile), target, key)


class HorizontalTests(unittest.TestCase):
    def test_measured_approach_both_directions(self):
        for columns, key, target in (([7, 7, 6, 5, 4, 3], "ArrowLeft", 2),
                                     ([2, 2, 3, 4, 5, 6], "ArrowRight", 7)):
            run = None
            for i, col in enumerate(columns):
                run = next_run(run, 940 + 4*i, col, target=target, key=key)
                if i < 5:
                    self.assertEqual(run.issued, i + 1)
            self.assertIsNone(run)
            self.assertEqual(next_run(run, 964, columns[-1], target=target, key=key).issued, 1)

    def test_stationary_or_caught_up(self):
        first = next_run(None, 940, 3)
        self.assertEqual(next_run(first, 944, 3).issued, 2)
        first = next_run(None, 940, 4)
        self.assertEqual(next_run(first, 944, 3).issued, 2)

    def test_discard_stale_or_incompatible_run(self):
        run = next_run(next_run(None, 940, 4), 944, 4)
        for opts in (
            {"updates": {"last_action": {"ok": False}}},
            {"updates": {"last_action": {"run_frame": 944}}},
            {"updates": {"last_action": {"dropped": True}}},
            {"updates": {"held": {"keys": []}}},
            {"updates": {"held": {"buttons": ["left"]}}},
            {"updates": {"info": {"grid_frames": 5}}},
            {"shape": ((0, 1),)}, {"pile": frozenset({(0, 12)})},
            {"key": "ArrowRight"}, {"target": 1}, {"row": 1}, {"row": 7},
        ):
            with self.subTest(opts=opts):
                self.assertEqual(next_run(run, 948, 3, **opts).issued, 1)
        self.assertEqual(next_run(run, 952, 3).issued, 1)


if __name__ == "__main__":
    unittest.main()
