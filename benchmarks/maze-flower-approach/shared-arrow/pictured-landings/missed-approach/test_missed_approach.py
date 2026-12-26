import unittest
from types import SimpleNamespace

from agent import DUNGEON_HEIGHT, DUNGEON_WIDTH, LateFlowerWalk, deadline_stair_step


class MissedApproach(unittest.TestCase):
    def setUp(self):
        self.chase = LateFlowerWalk()
        self.start = 5 * DUNGEON_WIDTH + 12
        self.flower = self.start - 3
        self.exit = self.start + 1

    def picture(self, player, flower):
        cells = ['#'] * (DUNGEON_WIDTH * DUNGEON_HEIGHT)
        for y in range(3, 9):
            for x in range(4, 18):
                cells[y * DUNGEON_WIDTH + x] = '.'
        cells[player], cells[self.exit], cells[flower] = '@', '>', 'f'
        return cells

    def turn(self, age, player, flower, charge, *, food=25, seconds=4.4, stop=False,
             receipt=None, corrupt=None, key='ArrowLeft'):
        frame = 80 + age
        info = dict(width=1600, height=1000, fps=20, grid_frames=4, remaining_s=seconds-age/20)
        ack = dict(ok=True, frame=frame, run_frame=frame-2, received_frame=frame-1,
                   tool='press_key' if age == 4 else 'skip')
        ack.update(receipt or {})
        obs = SimpleNamespace(frame=frame, info=info, last_action=ack)
        hud = dict(nutrients=food, floor=14, battery=charge, score=14*food)
        cells = self.picture(player, flower)
        if corrupt:
            corrupt(cells, hud, info)
        self.chase.observe(obs, cells, hud)
        if stop:
            self.chase.sent(SimpleNamespace(tool='skip', params={}))
            return
        move = deadline_stair_step(info, cells, player, self.exit, hud, key, self.chase)
        self.chase.sent(SimpleNamespace(tool='press_key', params={'key': move}))
        return move

    def first(self, **kwargs):
        self.assertEqual(self.turn(0, self.start, self.flower, 28, **kwargs), 'ArrowLeft')

    def waited(self, **kwargs):
        self.turn(4, self.start, self.flower, 28, stop=True, **kwargs)

    def missed(self, **kwargs):
        return self.turn(8, self.start-1, self.flower+DUNGEON_WIDTH, 27, **kwargs)

    def test_turn_back_after_acknowledged_miss(self):
        self.first()
        self.waited()
        self.assertEqual(self.missed(), 'ArrowRight')

    def test_keep_chasing_when_a_full_turn_remains(self):
        self.first(seconds=4.6)
        self.waited(seconds=4.6)
        self.assertEqual(self.missed(seconds=4.6), 'ArrowLeft')

    def test_receipt_gap_error_or_different_input_discards_evidence(self):
        for invalid in ({'ok':False}, {'dropped':True}, {'replaced':True}, {'notice':'late'},
                        {'error':'timeout'}, {'run_frame':80}, {'tool':'skip'}, {'frame':85}):
            with self.subTest(invalid=invalid):
                self.first()
                self.waited(receipt=invalid)
                self.assertEqual(self.missed(), 'ArrowLeft')
        self.first()
        self.assertEqual(self.missed(), 'ArrowLeft')
        self.first()
        self.waited()
        self.assertEqual(self.missed(receipt={'tool':'press_key'}), 'ArrowLeft')

    def test_counters_clock_terrain_and_target_continuity(self):
        for change in (lambda c,h,i: h.update(score=-1), lambda c,h,i: h.update(battery=26),
                       lambda c,h,i: h.update(nutrients=26,score=364),
                       lambda c,h,i: i.update(remaining_s=4.1), lambda c,h,i: i.update(width=100),
                       lambda c,h,i: c.__setitem__(self.start+2,'#'),
                       lambda c,h,i: c.__setitem__(self.start+2,'f')):
            with self.subTest(change=change):
                self.first()
                self.waited()
                self.assertEqual(self.missed(corrupt=change), 'ArrowLeft')

    def test_progress_toward_the_flower_keeps_the_approach(self):
        self.first()
        self.waited()
        self.assertEqual(self.turn(8, self.start-1, self.flower, 27), 'ArrowLeft')

    def test_visible_immediate_pickup_keeps_precedence(self):
        self.first()
        self.waited()
        self.assertEqual(self.turn(8, self.start-1, self.start-2, 27), 'ArrowLeft')
