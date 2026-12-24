from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from reader import Strip, recover, shifted


class HiddenStripTests(unittest.TestCase):
    width = 192
    field = (1 << width) - 1
    window = ((1 << 12) - 1) << 85

    def setUp(self):
        rng = random.Random(7302)
        self.marks = rng.getrandbits(self.width) | self.window << 1 | self.window >> 1

    def picture(self, seconds, dx=0):
        return Strip(seconds,self.width,shifted(self.marks,dx) & self.field,self.field)

    def test_recovers_both_directions_from_distinct_pictures(self):
        for sign in (-1,1):
            prior = [self.picture(.2,-2*sign),self.picture(.4,-sign)]
            now = self.picture(.6).hide(self.window)
            fg,bg,shifts = recover(now,prior,self.window,5)
            self.assertEqual((fg,bg),(self.window,0))
            self.assertEqual(shifts,[(.4,sign),(.2,2*sign)])

    def test_never_counts_one_photo_twice_or_an_old_photo(self):
        now = self.picture(1.4).hide(self.window)
        one = self.picture(1.2,-1)
        fg,bg,_ = recover(now,[self.picture(.2,-2),one,one],self.window,5)
        self.assertEqual((fg,bg),(0,0))

    def test_unknown_where_old_pixels_were_hidden_or_disagree(self):
        now = self.picture(.6).hide(self.window)
        a,b = self.picture(.2),self.picture(.4)
        test_bit = 1 << 91
        for old in [b.hide(test_bit), Strip(b.seconds,b.width,b.marks & ~(7 << 90),b.visible)]:
            self.assertEqual((recover(now,[a,old],self.window,5)[0] & test_bit),0)

    def test_repetitive_background_cannot_establish_translation(self):
        marks = int('1100' * 48,2)
        seq = [Strip(t,self.width,marks,self.field) for t in (.2,.4,.6)]
        self.assertEqual(recover(seq[2].hide(self.window),seq[:2],self.window,5), (0,0,[]))

    def test_cannot_peek_at_withheld_bits(self):
        now = self.picture(.6).hide(self.window)
        prior = [self.picture(.2,-2),self.picture(.4,-1)]
        poison = Strip(now.seconds,now.width,now.marks | self.window,now.visible)
        self.assertEqual(recover(now,prior,self.window,5), recover(poison,prior,self.window,5))
        with self.assertRaises(ValueError):
            recover(self.picture(.6),prior,self.window,5)


if __name__ == '__main__':
    unittest.main()
