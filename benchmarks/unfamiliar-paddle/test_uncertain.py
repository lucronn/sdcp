import unittest
from types import SimpleNamespace

from paddle import PaddlePlayer, Shape, moving_ball, paddle_controls


class UncertainPictures(unittest.TestCase):
    def test_controls_need_a_defended_side_and_a_paddle_goal(self):
        self.assertIsNone(
            paddle_controls("Use the arrow keys", "Keep the ball in play")
        )
        self.assertIsNone(
            paddle_controls("Use up and down arrows", "Return the ball with a paddle")
        )
        self.assertEqual(
            paddle_controls(
                "Use up and down arrows on the left paddle", "Return the ball"
            ),
            ("left", ("ArrowUp", "ArrowDown")),
        )
        self.assertEqual(
            paddle_controls(
                "Move the top paddle with left and right arrows", "Bounce the ball"
            ),
            ("top", ("ArrowLeft", "ArrowRight")),
        )

    def test_static_outgoing_and_ambiguous_pictures_have_no_incoming_track(self):
        paddle = Shape(40, 85, 20, 3)
        a, b, other = (Shape(x, y, 5, 5) for x, y in ((29, 30), (31, 34), (34, 35)))
        for first, second in (([a], [a]), ([b], [a]), ([a], [b, other])):
            self.assertIsNone(moving_ball(first, second, paddle, (100, 100)))
        self.assertEqual(moving_ball([a], [b], paddle, (100, 100)), (a, b))

    def test_duplicate_picture_drops_pending_movement_and_releases_a_held_key(self):
        player = PaddlePlayer(("bottom", ("ArrowLeft", "ArrowRight")))
        player.pulse = (50, 1, 0.15, 4)
        obs = SimpleNamespace(
            image=b"same",
            frames=[(0.3, b"same")],
            elapsed_s=0.4,
            held={"keys": ["ArrowRight"]},
        )
        self.assertEqual(
            player.decide(obs, None, None),
            ("wait", {"duration_ms": 1, "release_inputs": True}),
        )
        self.assertIsNone(player.pulse)
        obs.held = {}
        self.assertEqual(player.decide(obs, None, None), ("skip", {}))


if __name__ == "__main__":
    unittest.main()
