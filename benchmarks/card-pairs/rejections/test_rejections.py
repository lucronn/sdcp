import numpy as np
import test_card_pairs as original
from card_pairs import face_difference, same_settled_face


class RejectedPairsTest(original.PairsTest):
    def test_witnessed_mismatch_excludes_both_orders(self):
        self.assertEqual(self.turn(), 0)
        self.faces.add(0)
        self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 1)
        self.faces.add(1)
        for _ in range(3):
            self.assertIsNone(self.turn())
        self.faces.clear()
        self.assertEqual(self.turn(), 2)
        self.assertEqual(self.game.rejected, {(0, 1)})
        self.assertNotIn(1, self.game.available(0, [0, 1, 2, 3]))
        self.assertNotIn(0, self.game.available(1, [0, 1, 2, 3]))

    def test_receipt_without_a_second_face_cannot_prove_a_mismatch(self):
        self.assertEqual(self.turn(), 0)
        self.faces.add(0)
        self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 1)
        for _ in range(3):
            self.assertIsNone(self.turn())
        self.faces.clear()
        self.turn()
        self.assertFalse(self.game.rejected)

    def test_refused_second_click_does_not_teach_a_rejection(self):
        self.assertEqual(self.turn(), 0)
        self.faces.add(0)
        self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 1)
        self.assertEqual(self.turn(accepted=False), 1)
        self.assertFalse(self.game.rejected)
        self.assertNotIn(1, self.game.memory)

    def test_reset_to_all_backs_discards_the_last_boards_rejections(self):
        self.assertEqual(self.turn(), 0)
        self.game.finished.update((1, 2))
        self.game.rejected.add((0, 3))
        self.assertIsNone(self.turn())
        self.assertFalse(self.game.rejected)
        self.assertFalse(self.game.finished)
        self.assertIsNone(self.game.layout)

    def test_settled_face_between_sample_rows_matches_in_either_order(self):
        rng = np.random.default_rng(42)
        base = rng.integers(0, 256, size=(24, 24, 3), dtype=np.int16)
        shifted = (base + np.roll(base, -1, axis=0)) // 2
        self.assertGreater(face_difference(base, shifted), 17)
        self.assertTrue(same_settled_face(base, shifted))
        self.assertTrue(same_settled_face(shifted, base))
        self.assertFalse(same_settled_face(base, 255 - base))

    def two_retained_faces(self):
        self.assertEqual(self.turn(), 0)
        self.faces.add(0)
        self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 1)
        self.faces.add(1)
        # An earlier rejected pair closed 0.8 seconds after the second click.
        self.game.longest_rejection = 0.8
        for _ in range(14):
            probe = self.turn()
            if probe is not None:
                break
        self.assertEqual(probe, 2)
        self.assertEqual(self.game.retained, (0, 1))
        self.assertFalse(self.game.finished)

    def test_next_reveal_confirms_two_retained_faces(self):
        self.two_retained_faces()
        self.faces.add(2)
        self.assertIsNone(self.turn())
        self.assertEqual(self.turn(), 3)
        self.assertEqual(self.game.finished, {0, 1})
        self.assertIsNone(self.game.retained)

    def test_retained_pair_that_closes_is_still_a_rejection(self):
        self.two_retained_faces()
        self.faces.clear()
        self.assertIsNone(self.turn())
        self.assertEqual(self.game.rejected, {(0, 1)})
        self.assertFalse(self.game.finished)
