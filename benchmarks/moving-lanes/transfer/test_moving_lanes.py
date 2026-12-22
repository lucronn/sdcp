from io import BytesIO
import unittest
from dataclasses import replace

import numpy as np

from PIL import Image, ImageDraw

from moving_lanes import CrossingClock, Lane, TrafficHistory, crossing_keys, lane_shift, lanes_before_move, next_hop, read_board, road_to_pavement, runs


def photograph(offset=0, player=(3, 6), pitch=32, color='lime'):
    canvas = Image.new('RGB', (400, 290), 'white')
    draw = ImageDraw.Draw(canvas)
    x0, y0 = 21, 14
    draw.rectangle((x0, y0, x0+8*pitch-1, y0+7*pitch-1), fill='black')
    for row in (0,3,6):
        draw.rectangle((x0, y0+row*pitch, x0+8*pitch-1, y0+(row+1)*pitch-1), fill='silver')
    for row in (1,2,4,5):
        left = x0 + pitch + offset
        draw.rectangle((left,y0+row*pitch+1,left+2*pitch,y0+(row+1)*pitch-1),fill='silver')
    if player is not None:
        x,y = player
        draw.rectangle((x0+x*pitch+1,y0+y*pitch+1,x0+(x+1)*pitch-1,y0+(y+1)*pitch-1),fill=color)
    out = BytesIO()
    canvas.save(out, format='JPEG', quality=92)
    return out.getvalue()


class CrossingFromPictures(unittest.TestCase):
    def test_mirrored_colors_and_offset_court(self):
        for color in ('lime','red','blue'):
            with self.subTest(color=color):
                a=read_board(photograph(pitch=28,color=color))
                b=read_board(photograph(6,pitch=28,color=color))
                self.assertIsNotNone(a)
                self.assertEqual((a.row,a.divider),(6,3))
                self.assertAlmostEqual(a.pitch,14,delta=.5)
                self.assertAlmostEqual(lane_shift(a,b,1),3,delta=.6)
                self.assertEqual([s.kind for s in lanes_before_move(a,b,.15)],
                                 ['bank','water','water','bank','road','road','bank'])

    def test_empty_picture_or_no_player_declines(self):
        self.assertIsNone(read_board(photograph(player=None)))

    def test_hop_clock_uses_only_a_visible_half_row_transition(self):
        class Motion:
            def vertical_progress(self, picture, row, x, dy):
                return picture

        clock = CrossingClock()
        clock.pending = (1., 2, 15., -1)
        clock.observe(Motion(), [(1., .9), (1.1, None), (1.2, .25)], .4)
        self.assertEqual(clock.delay(.2, .05), .2)
        clock.observe(Motion(), [(1.3, .60), (1.35, .9)], .4)
        self.assertAlmostEqual(clock.delay(.2, .05), .275)
        clock.pending = (2., 2, 15., -1)
        clock.observe(Motion(), [(2.9, .9)], .4)
        self.assertIsNone(clock.pending)
        self.assertEqual(len(clock.samples), 1)

    def test_no_observed_motion_marks(self):
        a=read_board(photograph())
        self.assertIsNone(lane_shift(a,a,0))

    def test_clearance_covers_the_interval(self):
        road=Lane('road',10,[(30,50)])
        self.assertEqual(road.clearance(44,0,1),4)
        self.assertLess(road.clearance(44,0,2),0)
        self.assertEqual(road.swept_clearance(40, 0, 50, 1), 10)

    def test_road_route_needs_a_gap_to_the_pavement(self):
        b = read_board(photograph())
        lanes = [Lane("bank", 0, [(0, b.width)]) for _ in b.banks]
        self.assertEqual(road_to_pavement(b, lanes, .2, .3, .05), (-1, 0))
        lanes[b.divider+1] = Lane("road", 0, [])
        self.assertIsNone(road_to_pavement(b, lanes, .2, .3, .05))

    def test_traffic_history_requires_a_repeated_sequence_before_extending(self):
        board = read_board(photograph())
        row = board.divider + 1
        pattern = np.zeros(92, dtype=bool)
        for left, right in ((8,18), (55,67), (78,86)):
            pattern[left:right] = True
        history = TrafficHistory()
        for frame in range(31):
            strips = board.strips.copy()
            strips[row] = pattern[(np.arange(board.width)-4*frame) % len(pattern)]
            current = replace(board, strips=strips)
            history.record(frame*.2, current)
            if frame == 9:
                self.assertIsNone(history.repeated(row, .2))
        self.assertAlmostEqual(history.repeated(row, .2), 4.6)
        lanes = [Lane("bank", 0, [(0,board.width)]) for _ in board.banks]
        lanes[row] = Lane("road", 20, runs(~current.strips[row]))
        history.extend(current, lanes, .2, 2.)
        self.assertTrue(any(left < 0 for left, right in lanes[row].spans))
        changed = current.strips.copy()
        changed[row] = ~changed[row]
        history.record(6.2, replace(current, strips=changed))
        self.assertIsNone(history.repeated(row, .2))

    def test_stop_on_confirmed_far_bank(self):
        a=read_board(photograph(player=(2,0)))
        self.assertIsNone(next_hop(a,[],.2,.05))

    def test_requires_crossing_rules_and_a_movement_binding(self):
        goal='Cross the river on logs and avoid traffic.'
        self.assertIsNotNone(crossing_keys('move using arrow keys',goal))
        self.assertIsNone(crossing_keys('move using arrow keys','race the other cars around the track'))
        self.assertIsNone(crossing_keys('click to move',goal))
        self.assertIsNone(crossing_keys('move the camera with the arrow keys',goal))
        self.assertIsNone(crossing_keys('move with arrows','Do not cross the river on logs near traffic.'))
