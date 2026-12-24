from unittest import TestCase
from PIL import Image
from first_turns import separate


class RefillComponents(TestCase):
    def test_diagonal_edge_and_disconnected_pair_on_padded_rows(self):
        kept = Image.new("1", (10, 8))
        kept.paste(255, (1, 1, 4, 4))
        original = kept.copy()
        edge = [(4, 4), (5, 5)]
        speck = [(7, 6), (8, 6)]
        for point in edge + speck:
            original.putpixel(point, 255)
        masks, parts = separate(original.tobytes(), kept.tobytes(), *kept.size)
        self.assertEqual(
            [(p["kind"], p["points"]) for p in parts],
            [("attached", edge), ("detached", speck)],
        )
        for key, retained in (("attached", speck), ("detached", edge)):
            expected = kept.copy()
            for point in retained:
                expected.putpixel(point, 255)
            self.assertEqual(masks[key], expected.tobytes())
