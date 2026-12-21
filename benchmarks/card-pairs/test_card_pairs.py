import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

from agent import component_boxes, label_error, label_shape, label_shapes
from card_pairs import CardPairs, pair_controls


class PairsTest(unittest.TestCase):
    def setUp(self):
        self.game = CardPairs()
        self.time = 0.0
        self.last = None
        self.centers = [(50, 50), (125, 50), (50, 125), (125, 125)]
        self.faces = set()

    def turn(self, *, accepted=True, seconds=0.2):
        image = Image.new("RGB", (175, 175), "white")
        draw = ImageDraw.Draw(image)
        for i, (x, y) in enumerate(self.centers):
            draw.rectangle(
                (x - 28, y - 26, x + 28, y + 26),
                fill="#444444" if i not in self.faces else "#ffffdf",
            )
            if i in self.faces:
                if i in (0, 2):
                    draw.ellipse((x - 11, y - 11, x + 11, y + 11), fill="#00a070")
                else:
                    draw.rectangle((x - 11, y - 11, x + 11, y + 11), fill="#ff3636")
        self.time += seconds
        obs = SimpleNamespace(
            elapsed_s=self.time,
            last_action={"tool": self.last, "ok": accepted},
            info={"width": 175, "height": 175},
        )
        self.last, params = self.game.act(
            image, obs, component_boxes, label_shapes, label_shape, label_error
        )
        if self.last == "skip":
            return None
        p = params["x"], params["y"]
        return min(
            range(4),
            key=lambda n: sum((a - b) ** 2 for a, b in zip(self.centers[n], p)),
        )

    def test_requires_a_documented_pair_game(self):
        self.assertTrue(
            pair_controls("Click two cards to turn them over.", "Find matching pairs.")
        )
        self.assertFalse(
            pair_controls("Click matching tiles.", "Remove groups of the same color.")
        )
        self.assertFalse(
            pair_controls("Walk with the arrow keys.", "Find pairs of hidden cards.")
        )

    def test_learns_a_face_and_uses_it_after_the_card_is_covered(self):
        self.assertEqual(self.turn(), 0)
        self.faces.add(0)
        self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 1)
        self.faces.add(1)
        for _ in range(3):
            self.assertIsNone(self.turn())
        self.faces.clear()
        self.assertEqual(self.turn(), 2)
        self.faces.add(2)
        self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 0)
        self.faces.add(0)
        for _ in range(7):
            self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 3)
        self.assertEqual(self.game.finished, {0, 2})

    def test_refused_click_never_teaches_a_face(self):
        self.assertEqual(self.turn(), 0)
        self.assertEqual(self.turn(accepted=False), 0)
        self.assertFalse(self.game.memory)

    def test_a_gap_requires_another_current_picture(self):
        self.assertEqual(self.turn(), 0)
        self.faces.add(0)
        self.assertIsNone(self.turn(seconds=2.0))
        self.assertEqual(self.turn(), 1)

    def test_whole_scene_change_discards_old_faces(self):
        self.assertEqual(self.turn(), 0)
        self.faces.update(range(4))
        self.assertIsNone(self.turn())
        self.assertIsNone(self.game.layout)
        self.assertFalse(self.game.memory)
