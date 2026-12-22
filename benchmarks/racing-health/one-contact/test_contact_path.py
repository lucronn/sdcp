import itertools
import random
import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

import agent
from mask_windows import footprint_route


def routes(hit, gain, width, height, ticks, initial, start=(0,0)):
    ys = list(range(height))
    shifts = [height * (i+1) for i in range(ticks)]
    columns = [float(i)*1.1 for i in range(width)]
    rows = [float(i)*.025 for i in range(height)]
    config = (hit,gain,ys,shifts,columns,rows,*start,ticks)
    portable = agent.contact_course_plan(*config,15.,1.,(initial,.75))
    native = footprint_route(*config,penalty_cost=15.,credit_value=1.,horizontal=.045,
                             vertical=.45,first_contact=(initial,.75))
    return portable, native


def exhaustive(hit, gain, width, height, ticks, initial, start):
    legal = []
    motions = [(0,0,0.),(-1,0,.045),(1,0,.045),(0,-1,.45),(0,1,.45)]
    for moves in itertools.product(range(5),repeat=ticks):
        x,y = start
        already_hit = initial != 0
        inside_first = initial == 1
        prices = []
        for i, move in enumerate(moves,1):
            dx,dy,cost = motions[move]
            x,y = x+dx,y+dy
            if not (0<=x<width and 0<=y<height):
                break
            row = y - i*height
            contact = bool(hit[row] & (1<<x))
            price = x*1.1
            if contact:
                price += .75 if inside_first or not already_hit else 15.
            inside_first = contact and (inside_first or not already_hit)
            already_hit |= contact
            price -= 1. if gain[row] & (1<<x) else 0.
            prices.append((price,y*.025,cost))
        else:
            total=0.
            for price,bias,cost in reversed(prices):
                total=((total+price)+bias)+cost
            legal.append((total,moves))
    return list(min(legal)[1])


class ContactPathTests(unittest.TestCase):
    def test_first_unavoidable_hit_and_second_optional_hit(self):
        hit={-1:3,-2:0,-3:1};gain=dict.fromkeys(hit,0)
        self.assertEqual(routes(hit,gain,2,1,3,0),([0,0,2],[0,0,2]))
        self.assertEqual(routes({-1:1,-2:1,-3:1},gain,2,1,3,0),([0,0,0],[0,0,0]))

    def test_avoidance_preserves_allowance_for_a_later_hit(self):
        hit={-1:1,-2:0,-3:3};gain=dict.fromkeys(hit,0)
        self.assertEqual(routes(hit,gain,2,1,3,0),([2,1,0],[2,1,0]))

    def test_native_and_portable_match_every_legal_short_path(self):
        rng=random.Random(2937)
        for i in range(48):
            width,height,ticks=3,2,4
            hit={r:rng.randrange(1<<width) for r in range(-ticks*height,0)}
            gain={r:rng.randrange(1<<width) for r in hit}
            initial=i%3; start=(rng.randrange(width),rng.randrange(height))
            expected=exhaustive(hit,gain,width,height,ticks,initial,start)
            with self.subTest(i=i):
                self.assertEqual(routes(hit,gain,width,height,ticks,initial,start),(expected,expected))

    def test_queued_ticks_consume_only_a_contact_actually_crossed(self):
        obs=SimpleNamespace(frame=100,info={'grid_frames':4},program=[])
        mask=Image.new('L',(256,256));draw=ImageDraw.Draw(mask)
        draw.rectangle((122,185,130,190),fill=255)
        self.assertEqual(agent.queued_track_contact(mask,(128,200,1),obs,10),(128,200,agent.CONTACT_SPENT))
        obs.program=[dict(start_frame=100,end_frame=104,keys=['ArrowRight'])]
        mask=Image.new('L',(256,256));ImageDraw.Draw(mask).rectangle((145,153,154,165),fill=255)
        self.assertEqual(agent.queued_track_contact(mask,(128,200,1),obs,10),(152,200,agent.CONTACT_OPEN))
        obs.program=[]
        self.assertEqual(agent.queued_track_contact(mask,(128,200,1),obs,10),(128,200,agent.CONTACT_READY))
