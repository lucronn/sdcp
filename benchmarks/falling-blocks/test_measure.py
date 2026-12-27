"""Check a one-picture gap between the falling piece and the redrawn pile."""
import json
import unittest

from measure import HERE, board, contents, count_pile, split_clear


class SplitClearTest(unittest.TestCase):
    def test_recorded_landings(self):
        for study, game, frame, rows in (
            ("early-reveal", "c-reveal", 2149, 1),
            ("early-reveal", "d-combined", 3517, 1),
            ("early-reveal", "d-reveal", 2005, 1),
            ("first-shift", "c-trial", 3517, 2),
            ("first-shift", "f-trial", 1537, 2),
        ):
            with self.subTest(game=game):
                files = contents(HERE / study / (game + ".tar.xz"))
                timeline = {round(t * 20): key for packet in json.loads(files["pictures.json"])
                            for t, key in packet["recent"]}
                frames = {i: timeline[i] for i in range(frame - 2, frame + 1)}

                def picture(key):
                    return files["pictures/" + key + ".jpg"]

                landing, pile, after = [board(picture(k), (848, 720))[0] for k in frames.values()]
                self.assertEqual((len(landing) - len(pile), len(pile) - len(after)), (4, 10 * rows - 7))
                counted = count_pile(frames, picture, (848, 720))
                self.assertEqual(counted["clears"], [
                    dict(frame=frame, rows=rows, before=frames[frame - 1], after=frames[frame])
                ])
                incomplete = {frame - 2: frames[frame - 2], frame: frames[frame]}
                self.assertFalse(count_pile(incomplete, picture, (848, 720))["clears"])

    def test_small_losses_need_a_completed_row_and_a_matching_new_pile(self):
        pile = {(19, c) for c in range(6)} | {(18, 0)}
        landed = pile | {(19, c) for c in range(6, 10)}
        after = {(19, 0), (0, 3), (0, 4), (0, 5)}
        self.assertTrue(split_clear(landed, pile, after))
        self.assertFalse(split_clear(pile | {(17, c) for c in range(4)}, pile, after))
        self.assertFalse(split_clear(landed, pile, after - {(19, 0)} | {(19, 1)}))
        self.assertFalse(split_clear(landed, pile, after - {(0, 5)} | {(15, 5)}))


if __name__ == "__main__":
    unittest.main()
