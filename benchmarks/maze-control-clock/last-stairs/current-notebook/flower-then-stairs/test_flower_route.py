"""Exercise the proposed flower step on small visible mazes."""
import unittest


class FlowerExitTests(unittest.TestCase):
    def setUp(self):
        self.cells = ['#'] * 600
        self.player, self.exit = 301, 331
        self.cells[301:304] = '@.f'
        self.cells[331:334] = '>..'

    def fits(self, arrow='ArrowRight', charge=8, frames=52):
        from agent import affordable_flower_exit, dungeon_passages
        passages = dungeon_passages(tuple(c == '#' for c in self.cells))
        return affordable_flower_exit(self.cells, passages, self.player, self.exit,
                                     arrow, charge, frames, 4)

    def test_exact_clock_includes_contact_and_confirmation(self):
        # Two steps to the flower, three back to the stairs, one for contact.
        self.assertTrue(self.fits(frames=52))
        self.assertFalse(self.fits(frames=51))

    def test_last_charge_is_reserved_without_credit_for_pickup(self):
        self.assertTrue(self.fits(charge=7))
        self.assertFalse(self.fits(charge=6))

    def test_proposed_step_must_shorten_the_approach(self):
        self.cells[300] = '.'
        self.assertFalse(self.fits('ArrowLeft'))
        self.assertFalse(self.fits('ArrowUp'))
        self.assertFalse(self.fits('ArrowDown'))

    def test_stairs_cannot_be_crossed_to_reach_a_flower(self):
        self.cells[303] = '.'
        self.cells[361] = 'f'
        self.assertFalse(self.fits(frames=100))

    def test_disconnected_or_absent_flowers(self):
        self.cells[303] = '.'
        self.assertFalse(self.fits())
        self.cells[452] = 'f'
        self.assertFalse(self.fits())

    def test_full_player_uses_the_next_picture_and_clock(self):
        from agent import deadline_stair_step
        hud = dict(floor=9, nutrients=13, battery=8, score=117)
        def choice(seconds):
            return deadline_stair_step(dict(fps=20, grid_frames=4, remaining_s=seconds),
                                       self.cells, self.player, self.exit, hud, 'ArrowRight')
        self.assertEqual(choice(2.6), 'ArrowRight')
        self.assertEqual(choice(2.4), 'ArrowDown')
        self.cells[303] = '.'
        self.assertEqual(choice(2.6), 'ArrowDown')
