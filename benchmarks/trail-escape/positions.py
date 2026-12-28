"""Compare an installed trail fallback with independent open-cell component labels."""

from argparse import ArgumentParser
from collections import Counter, deque
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys


STEPS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def positions(seed):
    """Draw occupancy masks, including edge starts and both committed-cell counts."""
    rng = Random(seed)
    for wrap in (False, True):
        for heading in range(4):
            for i in range(512):
                width, height = rng.sample(range(5, 19), 2)
                start = rng.randrange(width), rng.randrange(height)
                if i % 4 == 0:
                    x, y = start
                    start = ((width - 1, y), (x, height - 1), (0, y), (x, 0))[heading]
                others = [(x, y) for y in range(height) for x in range(width) if (x, y) != start]
                rng.shuffle(others)
                count = rng.randint(2, len(others) * 2 // 3)
                occupied = {start, *others[:count]}
                length = len(occupied) - rng.randrange(2)
                vacated = None
                if i % 3 == 1:
                    vacated = others[count]
                elif i % 3 == 2:
                    dx, dy = STEPS[heading]
                    ahead = start[0] + dx, start[1] + dy
                    if wrap:
                        ahead = ahead[0] % width, ahead[1] % height
                    if ahead in others[count:]:
                        vacated = ahead
                yield start, heading, occupied, (width, height), wrap, length, vacated


def reference(start, heading, occupied, size, wrap, length, vacated):
    width, height = size

    def step(cell, direction):
        dx, dy = STEPS[direction]
        x, y = cell[0] + dx, cell[1] + dy
        return (x % width, y % height) if wrap else (x, y)

    # Label the entire free board once, independent of the order of candidate moves.
    unseen = {(x, y) for x in range(width) for y in range(height)} - occupied
    regions = {}
    while unseen:
        origin = unseen.pop()
        component = {origin}
        queue = deque([origin])
        while queue:
            cell = queue.popleft()
            for direction in range(4):
                adjacent = step(cell, direction)
                if adjacent in unseen:
                    unseen.remove(adjacent)
                    component.add(adjacent)
                    queue.append(adjacent)
        regions.update(dict.fromkeys(component, component))

    def rank(direction):
        cell = step(start, direction)
        area = len(regions.get(cell, ()))
        straight = 0
        # Even a wrapped ray stops at the occupied origin.
        while cell in regions:
            straight += 1
            cell = step(cell, direction)
        return area, straight

    forward = regions.get(step(start, heading), ())
    clockwise, counter = (heading + 1) % 4, (heading - 1) % 4
    right, left = rank(clockwise), rank(counter)
    best = clockwise if right >= left else counter
    space = max(right[0], left[0])
    if not forward:
        if not space:
            return None, "blocked_without_exit"
        return best, "blocked_turn"
    if len(forward) >= length:
        return None, "room_for_body"
    if vacated in forward:
        return None, "vacated_escape"
    if space < max(2 * len(forward), len(forward) + 4):
        return None, "insufficient_advantage"
    return best, "larger_exit"


def check(installed, seed):
    sys.path.insert(0, str(installed))
    import growing_trail

    source = installed / "growing_trail.py"
    if Path(growing_trail.__file__).resolve() != source.resolve():
        raise ValueError("Wrong growing_trail module loaded")
    counts = {"bounded": Counter(), "wrapped": Counter()}
    failures = []
    ledger = sha256()
    for index, case in enumerate(positions(seed)):
        start, heading, occupied, size, wrap, length, vacated = case
        expected, reason = reference(*case)
        counts["wrapped" if wrap else "bounded"][reason] += 1
        row = dict(index=index, size=size, wrap=wrap, start=start, heading=heading,
                   occupied=sorted(occupied), length=length, vacated=vacated,
                   expected=expected, reason=reason)
        try:
            actual = growing_trail.escape_turn(*case)
            row["actual"] = actual
            if type(actual) is not type(expected) or actual != expected:
                failures.append(row)
        except Exception as error:
            row["error"] = f"{type(error).__name__}: {error}"
            failures.append(row)
        ledger.update((json.dumps(row, sort_keys=True) + "\n").encode())
    total = sum(group.total() for group in counts.values())
    return dict(seed=seed, python=sys.version.split()[0], growing_trail=sha256(source.read_bytes()).hexdigest(),
                referee=sha256(Path(__file__).read_bytes()).hexdigest(), ledger_sha256=ledger.hexdigest(),
                positions=total, matched=total - len(failures), by_boundary=counts,
                mismatches=len(failures), examples=failures[:10], passed=not failures)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("installed", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    result = check(args.installed.resolve(), args.seed)
    with args.output.open("x") as output:
        print(json.dumps(result, indent=2), file=output)
    print(json.dumps({key: value for key, value in result.items() if key != "examples"}))
    raise SystemExit(0 if result["passed"] else 1)
