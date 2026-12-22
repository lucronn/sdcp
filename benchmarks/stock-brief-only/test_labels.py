import unittest

from practice_notebook import without_game_labels


class WithheldLabels(unittest.TestCase):
    def test_only_optional_labels_removed_without_mutating_input(self):
        for subset in ({"title": "sample"}, {"genre": None, "game_id": "sample", "title": "sample"}):
            with self.subTest(subset=subset):
                info = {"width": 400, "description": "Continue", "controls": ["Left", "Right"], **subset}
                original = {"info": info.copy(), "frames": [(0.2, b"picture")], "game_id": "unrelated outer field"}
                masked = without_game_labels(original)
                self.assertEqual(masked["info"], {k: info[k] for k in ("width", "description", "controls")})
                self.assertIs(masked["frames"], original["frames"])
                self.assertEqual(masked["game_id"], original["game_id"])
                self.assertEqual(original["info"], info)

    def test_already_anonymous_packet_is_preserved(self):
        for packet in ({}, {"info": None}, {"info": {}}, {"info": {"description": "Continue"}}):
            self.assertIs(without_game_labels(packet), packet)


if __name__ == "__main__":
    unittest.main()
