import itertools
import unittest

from agent import ARROWS, WASD, direction_keys, listed_direction_keys, sliding_keys


class MovementLegendTests(unittest.TestCase):
    goal = 'Tiles with the same number merge into one.'

    def test_same_letters_can_describe_every_permutation(self):
        for letters in itertools.permutations('bunx'):
            pairs = dict(zip(('down', 'up', 'right', 'left'), letters))
            brief = 'Walk one square with ' + ', '.join(f'{d}={k}' for d, k in pairs.items())
            self.assertEqual(direction_keys(brief), tuple(pairs[d] for d in ('right', 'down', 'left', 'up')))

    def test_tile_and_walking_grammars(self):
        self.assertEqual(sliding_keys('Slide the tiles using h (left), j (down), k (up), and l (right).', self.goal),
                         ('l', 'j', 'h', 'k'))
        self.assertEqual(direction_keys('Walk one square: w for down; a for right; d for left; s for up.'), ('a','w','d','s'))
        self.assertEqual(direction_keys('Walk: h moves left and j moves down and k moves up and l moves right.'), ('l','j','h','k'))

    def test_ambiguous_and_partial(self):
        for text in ('w=left, a=up, s=down', 'x=left, x=up, c=right, f=down',
                     'x=left, y=left, z=right, f=down', 's=left/up, n=up, c=right, f=down',
                     's=left, n=up, c=right, f=down, z=pause', 'shift=left, n=up, c=right, f=down'):
            self.assertFalse(direction_keys('Walk: ' + text))
        text = 'Walk: x=left, b=right, a=up, f=down. Walk: f=left, b=right, a=up, x=down.'
        self.assertFalse(direction_keys(text))

    def test_scope_is_part_of_the_binding(self):
        for prefix in ('Move the camera', 'Do not move', 'Move the selection cursor', 'Pan the map'):
            legend = prefix + ': h=left, j=down, k=up, l=right.'
            self.assertFalse(direction_keys(legend))
            self.assertFalse(sliding_keys(legend, self.goal))
        self.assertFalse(sliding_keys('Move the player: h=left, j=down, k=up, l=right.', self.goal))
        self.assertFalse(sliding_keys('Move the tiles: h=left, j=down, k=up, l=right.', 'Match three colors by swapping them.'))

    def test_conventional_controls_remain_available(self):
        for text, expected in (('Walk with the WASD keys to move a crate.', WASD),
                               ('Use the arrow keys to walk one square.', ARROWS)):
            self.assertIsNone(listed_direction_keys(text))
            self.assertEqual(direction_keys(text.lower()), expected)
        self.assertEqual(sliding_keys('Use your arrow keys to move the tiles.', self.goal), ARROWS)
