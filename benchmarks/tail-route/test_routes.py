"""Check growth, release timing, history invalidation and routes on small boards."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class ReleaseTests(unittest.TestCase):
    def test_departure_and_no_revisit(self):
        chain = ((1, 0), (2, 0), (2, 1), (1, 1))
        size = (3, 2)
        self.assertFalse(trail.release_layers(chain, (1, 0), size, False, 2))
        self.assertEqual(len(trail.release_layers(chain, (1, 0), size, False, 3)), 3)
        self.assertFalse(trail.release_layers(chain, chain[-1], size, False, 20))

    def test_ordered_suffix_growth_and_reset(self):
        player = trail.TrailPlayer(("D", "S", "A", "W"), True)
        player.grid = SimpleNamespace(xs=range(7), ys=range(5))
        for i in range(4):
            body = {((i + x) % 7, 1) for x in range(4, 7)}
            player.track((body, (3, 1)), i)
        self.assertEqual(player.chain, ((0, 1), (1, 1), (2, 1)))
        player.track((body | {(3, 1)}, None), 4)
        self.assertEqual(player.chain[-1], (3, 1))
        self.assertEqual(len(player.chain), 4)
        self.assertTrue(player.ate)
        player.track(({(2, 4), (3, 4)}, (1, 3)), 5)
        self.assertFalse(player.chain)
        player.track(None, 6)
        self.assertFalse(player.chain)

    def test_wrap_and_borders(self):
        chain = ((2, 2), (1, 2), (0, 2))
        self.assertEqual(len(trail.release_layers(chain, (6, 2), (7, 5), True, 1)), 1)
        self.assertFalse(trail.release_layers(chain, (6, 2), (7, 5), False, 1))

    def test_growth_keeps_the_tail(self):
        chain = ((1, 1), (2, 1), (3, 1))
        goal = (4, 1)
        with patch.object(trail, "release_layers", wraps=trail.release_layers) as search:
            self.assertEqual(trail.moving_turn(chain, 0, goal, (8, 6), False), 0)
        self.assertTrue(any(args[0] == chain + (goal,) for args, _ in search.call_args_list))

    def test_missing_or_bad_receipt_invalidates_history(self):
        player = trail.TrailPlayer(("D", "S", "A", "W"), False)
        player.chain = ((0, 1), (1, 1), (2, 1))
        player.timing.issue(4, 0, 1, True)
        player.timing.samples.extend([1, 1])
        player.stamp = .35
        packet = SimpleNamespace(frames=[(.4, b"x")], frame=8, info={"fps":20},
                                 elapsed_s=.4, image=b"x", last_action={"ok":False})
        with patch.object(player, "observe_picture"):
            self.assertEqual(player.decide(packet, None), trail.SKIP)
        self.assertFalse(player.chain)
        self.assertFalse(player.timing.samples)

    def test_forced_turn_and_incomplete_history(self):
        player = trail.TrailPlayer(("D", "S", "A", "W"), False)
        player.grid = SimpleNamespace(xs=range(12), ys=range(8))
        player.stamp = .35
        player.timing.samples.extend([1, 1])
        player.chain = ((3, 3), (4, 3))
        player.body = {(2, 3), (3, 3), (4, 3)}
        player.head = (4, 3)
        player.heading = 0
        player.food = (5, 4)
        packet = SimpleNamespace(frames=[(.4, b"x")], frame=8, info={"fps":20},
                                 elapsed_s=.4, image=b"x", last_action={})

        def update(*args):
            player.moved = .4
            player.timing.motion(0)

        with patch.object(player, "observe_picture", update):
            with patch.object(trail, "moving_turn", side_effect=AssertionError("incomplete history")):
                self.assertEqual(player.decide(packet, None), ("press_key", {"key":"S"}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    cli.add_argument("benchmarks", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.build.resolve() / "modules"), str(args.kit.resolve()),
                    str(args.benchmarks.resolve() / "trail-escape"),
                    str(args.benchmarks.resolve() / "growing-trail"),
                    str(Path(__file__).resolve().parent)]
    import growing_trail as trail
    assert Path(trail.__file__).resolve().parent == args.build.resolve() / "modules"
    suite = unittest.defaultTestLoader.loadTestsFromNames(
        ["__main__.ReleaseTests", "test_escape", "test_trail", "test_trail_legend"])
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)
