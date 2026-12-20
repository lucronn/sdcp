"""Enumerate all legal routes on small fields and compare the complete control sequence."""
from itertools import product
import json
from pathlib import Path
import random
import sys

STEPS = ((0, 0, 0.), (-1, 0, .045), (1, 0, .045), (0, -1, .45), (0, 1, .45))


def exhaustive(case):
    blocked, healing, ys, shifts, columns, rows, x, y, ticks, hit, credit = case
    ranked = None
    for moves in product(range(5), repeat=ticks):
        px, py, paid = x, y, False
        entries = []
        for shift, move in zip(shifts, moves):
            dx, dy, movement = STEPS[move]
            px, py = px + dx, py + dy
            if not (0 <= px < len(columns) and 0 <= py < len(ys)):
                break
            row, bit = ys[py] - shift, 1 << px
            new_pickup = not paid and bool(healing[row] & bit)
            price = columns[px] + (hit if blocked[row] & bit else 0.)
            entries.append((price - (credit if new_pickup else 0.), rows[py], movement))
            paid = paid or new_pickup
        else:
            cost = 0.
            for price, bias, movement in reversed(entries):
                cost = ((cost + price) + bias) + movement
            value = (cost, moves)
            if ranked is None or value < ranked:
                ranked = value
    return list(ranked[1])


def horizontal_fields(agent):
    from PIL import Image, ImageDraw
    count = 0
    for refill_x in (105, 112, 122, 137, 144, 155):
        for health in (.2, .91):
            stripe = Image.new('L',(256,256))
            ImageDraw.Draw(stripe).line((128,0,128,255),fill=255)
            hazard = Image.new('L',stripe.size)
            ImageDraw.Draw(hazard).rectangle((136,16,138,20),fill=255)
            pickup = Image.new('L',stripe.size)
            ImageDraw.Draw(pickup).rectangle((refill_x,12,refill_x+4,22),fill=255)
            chosen = agent.track_route(stripe,hazard,pickup,(128,57,health),4,0)
            prices = []
            for moves in product((0,-1,1),repeat=5):
                x, cost, paid = 128, 0., False
                for tick, step in enumerate(moves,1):
                    x += 6*step
                    y = 57-(4+tick)*6
                    box = (x-10,y-12,x+11,y+13)
                    distance = abs(x-128)
                    cost += (distance>7) + .012*distance + .025*abs(step)
                    if hazard.crop(box).getbbox():cost += 14
                    if health<.85 and not paid and pickup.crop(box).getbbox():
                        cost -= 3*(1-health)
                        paid = True
                prices.append((moves[:4],cost))
            best = min(cost for _,cost in prices)
            actual = min(cost for moves,cost in prices if moves==tuple(chosen))
            assert abs(best-actual)<1e-10
            count += 1
    return count


def run():
    import agent
    import mask_windows as windows
    assert windows.native_route(True) is not None
    cases = []
    # Three ticks on the same pickup would reward drifting off the stripe repeatedly.
    cases.append(({0:0}, {0:1}, [0], [0]*4, [.60,0.], [0.], 1,0,4,10.,1.))
    # A worthwhile refill still pays on entry.
    cases.append(({0:0}, {0:1}, [0], [0]*3, [.10,0.], [0.], 1,0,3,10.,2.))
    rng = random.Random(26891)
    for _ in range(80):
        width, height, ticks = rng.randint(2,4), rng.randint(1,3), rng.randint(2,4)
        ys, shifts = list(range(height)), list(range(ticks))
        keys = {y-s for s in shifts for y in ys}
        masks = lambda: {k:rng.randrange(1<<width) for k in sorted(keys)}
        cases.append((masks(),masks(),ys,shifts,[rng.choice([0.,.7,1.8]) for _ in range(width)],
                      [rng.choice([0.,.05]) for _ in ys],rng.randrange(width),rng.randrange(height),
                      ticks,rng.choice([0.,2.,14.]),rng.choice([0.,.6,3.])))
    changed = 0
    for case in cases:
        hit, bonus = case[-2:]
        expected = exhaustive(case)
        assert agent.next_refill_plan(*case) == expected
        native = windows.footprint_route(*case[:-2],penalty_cost=hit,credit_value=bonus,
                                         horizontal=.045,vertical=.45,single_credit=True)
        assert native == expected, (case, native, expected)
        old = windows.footprint_route(*case[:-2],penalty_cost=hit,credit_value=bonus,
                                      horizontal=.045,vertical=.45)
        changed += old != expected
    assert changed > 0
    return {'exhaustive_fields':len(cases),'changed_vs_repeated_credit':changed,
            'horizontal_fields':horizontal_fields(agent)}


if __name__ == '__main__':
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
    print(json.dumps(run(),indent=2))
