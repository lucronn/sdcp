"""Exercise documented control selection and the inverse thumbnail transform."""
import unittest

from paddle import paddle_controls, pointer_coordinates


class PointerCourtTest(unittest.TestCase):
    goal = "Bounce the ball with the paddle."

    def test_only_documented_positioning(self):
        for controls in ("Click to launch from the bottom paddle.",
                         "Move the mouse to launch a ball from the bottom paddle.",
                         "Do not move the mouse to position the bottom paddle.",
                         "Move the mouse to change the speed of the bottom paddle.",
                         "Move the mouse to position the paddle.",
                         "Move the mouse to position either the top or bottom paddle."):
            with self.subTest(controls=controls):
                self.assertIsNone(paddle_controls(controls, self.goal))
        self.assertEqual(paddle_controls("Move the mouse to position the bottom paddle.", self.goal), ("bottom", ()))
        self.assertEqual(paddle_controls("The right paddle follows the pointer.", self.goal), ("right", ()))

    def test_explicit_keys_keep_priority(self):
        controls = "Move the bottom paddle with left and right arrow keys. The bottom paddle follows the mouse."
        self.assertEqual(paddle_controls(controls, self.goal), ("bottom", ("ArrowLeft", "ArrowRight")))

    def test_pixel_centers_on_four_sides(self):
        expected = {"bottom": (101, 521), "top": (101, 79), "left": (79, 101), "right": (721, 101)}
        for side, pair in expected.items():
            vertical = side in ("left", "right")
            pos = pointer_coordinates(side, 50, 360 if vertical else 260,
                                      (300, 400) if vertical else (400, 300), (800, 600))
            self.assertEqual((pos["x"], pos["y"]), pair)
        self.assertIsNone(pointer_coordinates("top", 50, 260, (400, 300), (None, 600)))


if __name__ == "__main__":
    unittest.main()
