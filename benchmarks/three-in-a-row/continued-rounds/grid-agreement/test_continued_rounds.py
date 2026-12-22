from types import SimpleNamespace
import unittest
from unittest.mock import patch

from line_board import LineBoard, multiple_rounds, read_board, result_button


class ContinuedRoundTests(unittest.TestCase):
    def test_only_advance_when_the_goal_and_control_request_it(self):
        self.assertTrue(multiple_rounds('after the result, click next round.', 'play as many rounds as possible.'))
        self.assertFalse(multiple_rounds('click new game.', 'play as many rounds as possible.'))
        self.assertFalse(multiple_rounds('click next round.', 'win the first round.'))

    def test_button_pair_must_be_distinct_and_on_the_same_row(self):
        for leave in (None, (.8,.6), (.55,.6), (.3,.3)):
            points={'next round':(.56,.6), 'quit':leave}
            self.assertIsNone(result_button(None, lambda image, name: points[name]))

    def test_result_click_once_then_wait_for_a_confirmed_empty_board(self):
        face = SimpleNamespace(width=100, height=100)
        cells = [(10+x*30,10+y*30) for y in range(3) for x in range(3)]
        grids = {b'modal':None,b'old':('XXXOO....',cells),b'new':('.........',cells)}
        labels = {'next round':(.65,.64),'quit':(.32,.64)}
        obs=SimpleNamespace(info={'width':100,'height':100},image=b'modal',last_action={})
        actor=LineBoard(True)
        actor.started=True
        actor.selected=2
        def turn(pic, ack=None):
            obs.image,obs.last_action=pic,ack or {}
            with patch('line_board.read_board',return_value=grids[pic]):
                return actor.decide(obs,lambda *_: face,lambda image,name:labels[name],None)
        self.assertEqual(turn(b'modal')[0],'skip')
        self.assertEqual(turn(b'modal'),('click',{'x':65,'y':64}))
        self.assertEqual(turn(b'modal', {'tool':'click','ok':True})[0],'skip')
        self.assertEqual(turn(b'old')[0],'skip')
        self.assertEqual(turn(b'old')[0],'skip')
        self.assertEqual(turn(b'new')[0],'skip')
        self.assertEqual(turn(b'new'),('click',{'x':40,'y':40}))

    def test_single_round_does_not_click_the_terminal_panel(self):
        actor=LineBoard()
        actor.started=True
        actor.selected=6
        obs=SimpleNamespace(image=b'result',info={'width':440,'height':760},last_action={})
        def unexpected(*args):
            self.fail('A single-round request should not look for Next Round')
        with patch('line_board.read_board',return_value=None):
            for _ in range(3):
                self.assertEqual(actor.decide(obs,lambda *_:None,unexpected,None),('skip',{}))

    def test_rereads_a_stable_unreadable_menu_at_one_new_scale_per_turn(self):
        actor=LineBoard(True)
        widths=[]
        def thumb(jpeg,width):
            widths.append(width)
            return width
        def label(width,text):
            if width==480 and text=='new game (vs cpu)':
                return (.5,.9)
        obs=SimpleNamespace(image=b'menu',info={'width':440,'height':760},last_action={})
        with patch('line_board.read_board',return_value=None):
            self.assertEqual(actor.decide(obs,thumb,label,None)[0],'skip')
            self.assertEqual(widths,[440])
            self.assertEqual(actor.decide(obs,thumb,label,None)[0],'skip')
            self.assertEqual(widths,[440,480])
            self.assertEqual(actor.decide(obs,thumb,label,None),('click',{'x':220,'y':684}))
            self.assertEqual(widths,[440,480])

    def test_single_word_start_needs_spatial_agreement_at_distinct_scales(self):
        actor=LineBoard()
        def label(width,text):
            if text=='new game':
                return (.5,.3) if width==440 else (.5,.8)
        self.assertIsNone(actor.panel(440,label))
        self.assertIsNone(actor.panel(480,label))
        self.assertEqual(actor.panel(500,label),('menu',(.5,.8)))


    def test_close_fits_use_the_median_cell_centers(self):
        fits = [((x, x+100, x+200), (100, 200, 300)) for x in (99, 101, 100)]
        with patch('line_board.read_mark', return_value='.'):
            marks, cells = read_board(None, lambda _: fits)
        self.assertEqual(marks, '.........')
        self.assertEqual(cells[4], (200, 200))

    def test_close_fits_with_different_marks_are_ambiguous(self):
        fits = [((100, 200, 300), (100, 200, 300)), ((101, 201, 301), (100, 200, 300))]
        with patch('line_board.read_mark', side_effect=lambda _, x, y, p: 'X' if x==101 else '.'):
            self.assertIsNone(read_board(None, lambda _: fits))

    def test_shifted_fits_with_identical_marks_are_ambiguous(self):
        fits = [((x, x+100, x+200), (100, 200, 300)) for x in (100, 104, 108)]
        with patch('line_board.read_mark', return_value='.'):
            self.assertIsNone(read_board(None, lambda _: fits))
