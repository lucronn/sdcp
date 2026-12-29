"""Check planner decisions against timed cell sets and an explicit tail-first queue."""

from argparse import ArgumentParser
from collections import Counter, deque
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from random import Random
import sys
from time import perf_counter_ns


NOTEBOOK = "88acccb1cd01180cdee29193558a34b7343a546993d1e6eea352a5aafff889a2"
MODULE = "5f9a777ff5b434ea5db2779888dd2913c0af6492644c994839ec85cbcee5f8ad"
SIZES = ((6, 5), (9, 8), (8, 13), (25, 25))
SEED = 731652109
PER_GRID = 512


def neighbors(size, wrap):
    width, height = size
    graph = {}
    for y in range(height):
        for x in range(width):
            adjacent = [(x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1)]
            if wrap:
                graph[x, y] = [(u % width, v % height) for u, v in adjacent]
            else:
                graph[x, y] = [(u, v) if 0 <= u < width and 0 <= v < height else None
                               for u, v in adjacent]
    return graph


def position(rng, graph, index):
    """Grow a self-avoiding walk backwards from the head."""
    walk = [rng.choice(list(graph))]
    taken = {walk[0], None}
    for _ in range(rng.randint(3, len(graph) - 2)):
        choices = [p for p in graph[walk[-1]] if p not in taken]
        if not choices:
            break
        walk.append(rng.choice(choices))
        taken.add(walk[-1])
    chain = tuple(reversed(walk))
    heading = graph[chain[-2]].index(chain[-1])
    near = [p for p in graph[chain[-1]] if p not in taken]
    food = rng.choice(near if index % 8 == 1 and near else [p for p in graph if p not in taken])
    return chain, heading, food


def frontiers(chain, goal, graph, limit):
    """A segment leaving on move k can be entered on move k+1."""
    departure = {p: k for k, p in enumerate(chain, 1)}
    seen = {chain[-1]}
    layers = [seen.copy()]
    for move in range(1, limit + 1):
        layer = {p for q in layers[-1] for p in graph[q]
                 if p is not None and p not in seen and move > departure.get(p, 0)}
        if not layer:
            break
        if goal in layer:
            return layers
        layers.append(layer)
        seen.update(layer)
    return []


def advance(chain, path, graph, counts, grow):
    """Check occupancy before freeing a square. Eating preserves the last segment."""
    body = deque(chain)
    assert len(set(path)) == len(path)
    for i, cell in enumerate(path):
        head = body[-1]
        assert cell in graph and cell in graph[head] and cell not in body
        counts["steps"] += 1
        counts["wrap_steps"] += max(abs(head[0] - cell[0]), abs(head[1] - cell[1])) > 1
        counts["entered_vacated_cell"] += cell in chain
        body.append(cell)
        if grow and i == len(path) - 1:
            counts["meals_simulated"] += 1
        else:
            body.popleft()
    assert len(body) == len(chain) + int(grow)
    return tuple(body)


def verify(player, size, wrap, graph, chain, heading, food, counts):
    def check(body, goal, orientation, limit, grow):
        layers = player.release_layers(body, goal, size, wrap, limit)
        expected = frontiers(body, goal, graph, limit)
        counts["searches"] += 1
        assert len(layers) == len(expected)
        if not layers:
            counts["no_path"] += 1
            return ()
        for mask, cells in zip(layers, expected, strict=True):
            assert mask == sum(1 << (y * size[0] + x) for x, y in cells)
        path = player.food_path(layers, goal, orientation, size, wrap)
        assert len(path) == len(expected) and path[-1] == goal and body[-1] not in path
        assert all(cell in layer for cell, layer in zip(path[:-1], expected[1:], strict=True))
        assert not player.release_layers(body, goal, size, wrap, len(path) - 1)
        advance(body, path, graph, counts, grow)
        counts["witnesses"] += 1
        return path

    # Time only the production decision, excluding all reference work.
    start = perf_counter_ns()
    result = player.moving_turn(chain, heading, food, size, wrap)
    elapsed = perf_counter_ns() - start
    meals, exits = [], []
    for turn in (heading, (heading + 1) % 4, (heading - 1) % 4):
        first = graph[chain[-1]][turn]
        if first is None or first in chain:
            continue
        # The planner first checks an ordinary one-step exit. A meal also
        # needs an escape from the independently replayed, longer body.
        moved = advance(chain, (first,), graph, counts, False)
        escape = check(moved, moved[0], turn, 120, False)
        if not escape:
            continue
        if first != food:
            exits.append((len(escape), turn))
        if food is None:
            continue
        path = (first,)
        if first != food:
            rest = check(moved, food, turn, 80, True)
            if not rest:
                continue
            path += rest
        grown = advance(chain, path, graph, counts, True)
        if check(grown, grown[0], turn, 80, False):
            edges = sum(p in chain for p in graph[first])
            meals.append((len(path), -edges, turn))
        else:
            counts["failed_growth_escape"] += 1
    if meals:
        assert result == min(meals, key=lambda item: item[:2])[2]
        counts["food_turns"] += 1
        counts["immediate_food"] += graph[chain[-1]][result] == food
    elif exits:
        assert result == max(exits, key=lambda item: item[0])[1]
        counts["tail_turns"] += 1
    else:
        assert result is None
        counts["abstentions"] += 1
    return elapsed


def run(build):
    root = build.resolve() / "modules"
    assert sha256((build / "sdcp-contest.ipynb").read_bytes()).hexdigest() == NOTEBOOK
    assert sha256((root / "growing_trail.py").read_bytes()).hexdigest() == MODULE
    sys.path.insert(0, str(root))
    import growing_trail as player

    assert Path(player.__file__) == root / "growing_trail.py"
    rng = Random(SEED)
    counts = Counter()
    timings = []
    chains = set()
    for size in SIZES:
        for wrap in (False, True):
            graph = neighbors(size, wrap)
            for i in range(PER_GRID):
                chain, heading, food = position(rng, graph, i)
                while chain in chains:
                    chain, heading, food = position(rng, graph, i)
                assert len(chain) == len(set(chain)) >= 4
                assert all(q in graph[p] for p, q in zip(chain, chain[1:]))
                assert food not in chain
                chains.add(chain)
                if i % 8 == 0:
                    food = None
                counts["wrapped" if wrap else "bounded"] += 1
                counts["unknown_food"] += food is None
                try:
                    timings.append(verify(player, size, wrap, graph, chain, heading, food, counts))
                except AssertionError as error:
                    raise AssertionError((size, wrap, i, chain, heading, food)) from error
    timings.sort()
    latency = {str(p): timings[ceil(len(timings) * p / 100) - 1] / 1e6 for p in (50, 95, 99, 100)}
    return dict(notebook=NOTEBOOK, module=MODULE, script=sha256(Path(__file__).read_bytes()).hexdigest(),
                python=sys.version.split()[0], seed=SEED, sizes=SIZES, per_grid_per_topology=PER_GRID,
                unique_chains=len(chains), min_length=min(map(len, chains)), max_length=max(map(len, chains)),
                decisions=len(timings), checks=counts, moving_turn_ms=latency)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with assertions enabled")
    report = run(args.build)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(json.dumps(report))
