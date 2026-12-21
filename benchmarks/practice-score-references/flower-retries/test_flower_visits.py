import unittest

from agent import FlowerVisits


def room(player, flower, battery=None):
    cells = ['#']*600
    for y in range(1,5):
        for x in range(1,11):
            cells[30*y+x] = '.'
    cells[130] = '>'
    if battery is not None:
        cells[battery] = 'b'
    cells[player], cells[flower] = '@', 'f'
    return cells


def hud(fuel, food=3):
    return dict(floor=2, battery=fuel, nutrients=food, score=2*food)


class FlowerVisitTests(unittest.TestCase):
    def setUp(self):
        self.memory = FlowerVisits()

    def visit(self, charge):
        return ((2, ''.join(room(62,67))), ('normal', True), 3, charge)

    def remember(self):
        visit = self.visit(16)
        for i,(player,flower) in enumerate([(62,67),(92,66),(93,65),(94,64)]):
            cells = room(player,flower)
            self.memory.observe(visit,cells,hud(16-i),True)
            self.assertIsNone(self.memory.route(cells,player,130,16-i,50,'ArrowLeft'))
        self.memory.observe(None,[],{},False)

    def test_paid_moves_align_a_revisit_and_the_catch_can_use_its_last_charge(self):
        self.remember()
        retry = self.visit(4)
        cells = room(62,67)
        self.memory.observe(retry,cells,hud(4),True)
        self.assertIsNone(self.memory.route(cells,62,130,4,50,'ArrowLeft'))
        cells = room(92,66)
        for _ in range(3):
            self.memory.observe(retry,cells,hud(3),True)
        self.assertEqual(len(self.memory.prefix),2)
        self.assertIn(self.memory.route(cells,92,130,3,50,'ArrowLeft'),('ArrowRight','ArrowUp'))
        self.assertIsNone(self.memory.route(cells,92,130,2,50,'ArrowLeft'))
        self.assertIsNone(self.memory.route(cells,92,130,3,None,'ArrowLeft'))

    def test_mismatched_flowers_or_missing_visit_stop_recalled_arrows(self):
        self.remember()
        retry = self.visit(4)
        self.memory.observe(retry,room(62,67),hud(4),True)
        different = room(92,68)
        self.memory.observe(retry,different,hud(3),True)
        self.assertIsNone(self.memory.route(different,92,130,3,50,'ArrowLeft'))
        self.memory.observe(retry,room(93,65),hud(2),True)
        self.assertIsNone(self.memory.reference)
        self.memory.observe(None,[],{},False)
        self.assertFalse(self.memory.recording)

    def test_only_a_pictured_battery_can_pay_for_a_charge_increase(self):
        cells = room(62,67,63)
        visit = ((2,''.join(cells)),None,3,8)
        self.memory.observe(visit,cells,hud(8),True)
        self.memory.observe(visit,room(63,66),hud(13),True)
        self.assertEqual(len(self.memory.prefix),2)
        self.memory.observe(visit,room(64,65),hud(18),True)
        self.assertFalse(self.memory.recording)

    def test_an_interrupted_or_ambiguous_reading_does_not_join_two_segments(self):
        self.remember()
        retry = self.visit(4)
        self.memory.observe(retry,room(62,67),hud(4),True)
        self.memory.observe(retry,[],{},False)
        self.memory.observe(retry,room(92,66),hud(3),True)
        self.assertFalse(self.memory.recording)
        self.assertIsNone(self.memory.route(room(92,66),92,130,3,50,'ArrowLeft'))
