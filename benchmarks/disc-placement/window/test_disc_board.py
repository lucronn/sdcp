import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

from disc_board import (DIAGONAL, OTHER_DIAGONAL, DiscPlayer, bits, choose, disc_side,
                        legal, our_turn_after, place, read_board)


def draw(board, pitch=36, origin=(40, 20), surface='#448260'):
    x, y = origin
    image = Image.new('RGB', (2*x+8*pitch, 2*y+8*pitch), 'white')
    pen = ImageDraw.Draw(image)
    for i in range(64):
        row, col = divmod(i, 8)
        left, top = x+col*pitch, y+row*pitch
        pen.rectangle((left, top, left+pitch-1, top+pitch-1), fill=surface, outline='#222222')
        if (board[0] | board[1]) & (1 << i):
            margin = pitch // 6
            pen.ellipse((left+margin, top+margin, left+pitch-margin, top+pitch-margin),
                        fill='black' if board[0] & (1 << i) else 'white')
    return image


def observation(image, seconds):
    return SimpleNamespace(info=dict(width=image.width,height=image.height), image=image, elapsed_s=seconds)


class TestDiscBoard(unittest.TestCase):
    def setUp(self):
        self.opening = OTHER_DIAGONAL, DIAGONAL

    def test_side_requires_placement_objective_and_unique_assignment(self):
        controls = 'Place a disk by clicking an empty square.'
        self.assertEqual(disc_side(controls, 'As white, capture a line and have the most disks.'), 'white')
        self.assertIsNone(disc_side(controls, 'You play black. As white, flip the most disks.'))
        self.assertIsNone(disc_side(controls, 'As black, clear the most disks.'))
        self.assertIsNone(disc_side('Arrow keys move.', 'As black, flip more discs.'))

    def test_multiple_directions_and_no_wrap(self):
        self.assertEqual(list(bits(legal(*self.opening))), [1<<i for i in (19,26,37,44)])
        own, other = (1<<0) | (1<<16), (1<<1) | (1<<9)
        self.assertEqual(place(own, other, 1<<2), (own | other | (1<<2), 0))
        self.assertIsNone(place(1<<6, 1<<7, 1<<8))
        self.assertEqual(legal(1<<6, 1<<7), 0)
        self.assertIsNone(place(*self.opening, 1<<28))

    def test_selects_available_corner_in_tactical_position(self):
        # Generate a non-terminal position by legal play and compare with a corner move.
        own, other = self.opening
        for _ in range(5):
            move = next(bits(legal(own, other)))
            mine, theirs = place(own, other, move)
            own, other = theirs, mine
        self.assertTrue(legal(own, other) & 1)
        self.assertEqual(choose(own, other), 1)

    def test_reading_scales_and_rejects_conflicting_marks(self):
        for pitch, offset, hue in ((22,(14,34),'#437b97'), (47,(60,18),'#448260')):
            image = draw(self.opening, pitch, offset, hue)
            self.assertEqual(read_board(image)[0], self.opening)
            x, y = offset
            ImageDraw.Draw(image).rectangle((x+pitch*.3,y+pitch*.3,x+pitch*.7,y+pitch*.7), fill='red')
            self.assertIsNone(read_board(image))

    def test_waits_for_visible_reply_and_tracks_assigned_side(self):
        black = DiscPlayer('black')
        white = DiscPlayer('white')
        same = lambda im, size: im
        current = draw(self.opening)
        first = observation(current, .2)
        self.assertEqual(black.decide(first,same)[0], 'click')
        self.assertEqual(white.decide(first,same)[0], 'skip')
        self.assertEqual(black.decide(observation(current,.4),same)[0], 'skip')
        after = black.expected
        theirs = draw(after)
        self.assertEqual(black.decide(observation(theirs,.6),same)[0], 'skip')
        self.assertEqual(white.decide(observation(theirs,.6),same)[0], 'click')
        white_bits, black_bits = white.expected
        response = draw((black_bits, white_bits))
        self.assertEqual(black.decide(observation(response,.8),same)[0], 'click')

    def test_opponent_pass_and_terminal(self):
        self.assertTrue(our_turn_after(1<<0,1<<1,(1<<0,1<<1)))
        self.assertFalse(our_turn_after(7,0,(7,0)))
        self.assertFalse(our_turn_after(*self.opening, (0,0)))

    def test_adjoining_control_and_crowded_board(self):
        pitch=32
        im=draw(self.opening,pitch,(15,30))
        # A colored control below the board shares its projection.
        ImageDraw.Draw(im).rectangle((16,30+8*pitch+1,120,30+8*pitch+8),fill='#009020')
        board,box=read_board(im)
        self.assertEqual(board,self.opening)
        next_board=place(*self.opening,choose(*self.opening))
        self.assertEqual(read_board(draw(next_board,pitch,(15,30)),box)[0], next_board)
