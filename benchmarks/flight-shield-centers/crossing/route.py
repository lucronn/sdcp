"""Estimate the closest approach during a change of direction in flight practice."""
from math import hypot
from agent import component_boxes


def flight_rivals(wings):
    """Find two aligned wings or the connected red silhouette in a flash."""
    boxes = [b for b in component_boxes(wings) if 3 <= b[2]-b[0] <= 7 and 2 <= b[3]-b[1] <= 9]
    if len(boxes) > 60:
        return ()
    rivals = []
    for left, top, right, bottom in boxes:
        if bottom - top >= 6:
            rivals.append(((left+right-1)/2, (top+bottom-1)/2))
        elif bottom - top <= 4:
            matches = [(a, b, c, e) for a, b, c, e in boxes
                       if 1 <= b-bottom <= 4 and e-b <= 4 and 6 <= e-top <= 9
                       and abs(left-a) <= 1 and abs(right-c) <= 1]
            if len(matches) == 1:
                a, b, c, e = matches[0]
                rivals.append(((left+right+a+c-2)/4, (top+e-1)/2))
    return tuple(rivals)


def approaching_rivals(old, current, ship):
    threats = []
    for x, y in current:
        if abs(x-ship[0]) > 36 or abs(y-ship[1]) > 40:
            continue
        matches = [(ox, oy) for ox, oy in old if 2.5 <= ox-x <= 5 and abs(oy-y) <= 8]
        if len(matches) == 1:
            ox, oy = matches[0]
            if sum(2.5 <= ox-a <= 5 and abs(oy-b) <= 8 for a, b in current) > 1:
                continue
            threats.append((x, y, x-ox, y-oy))
    return threats


def flight_velocity(keys, drift):
    """Movement measured over four frames on the 200-pixel camera."""
    dx = int("d" in keys) - int("a" in keys)
    dy = int("s" in keys) - int("w" in keys)
    gain = 7.5 / max(1, hypot(dx, dy))
    return .26 * drift[0] + gain * dx, .26 * drift[1] + gain * dy


def clearance(ship, held, drift, keys, threats):
    vx, vy = flight_velocity(held, drift)
    ax, ay = flight_velocity(keys, (vx, vy))
    nearest = 200.
    # The already held keys determine most of the first interval.
    for t in (1.5, 2., 2.5):
        px, py = ship[0]+vx+ax*(t-1), ship[1]+vy+ay*(t-1)
        for x, y, dx, dy in threats:
            nearest = min(nearest, hypot(x+t*dx-px, y+t*dy-py))
    return nearest


def crossing_route(ship, held, drift, keys, threats):
    if not keys or not threats:
        return None
    risk = clearance(ship, held, drift, keys, threats)
    if risk > 8 or min(hypot(x - ship[0], y - ship[1]) for x, y, _, _ in threats) - risk < 6:
        return None
    vx, vy = flight_velocity(held, drift)
    options = (("a",), ("d",), ("w",), ("s",), ("a", "w"), ("d", "w"), ("a", "s"), ("d", "s"))
    best = None
    best_score = 0.
    for choice in options:
        ax, ay = flight_velocity(choice, (vx, vy))
        if not (5 <= ship[0] + vx + ax * 1.5 <= 194 and 7 <= ship[1] + vy + ay * 1.5 <= 107):
            continue
        gap = clearance(ship, held, drift, choice, threats)
        if gap < max(10, risk + 4):
            continue
        score = min(gap, 15) + len(set(keys) & set(choice))
        if score > best_score:
            best = dict(keys=list(choice), gap=round(risk, 2), revised_gap=round(gap, 2))
            best_score = score
    return best
