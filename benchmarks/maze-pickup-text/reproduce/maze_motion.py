"""Measure successive flower positions solely from the public maze pictures."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256


def adjacent(a, b):
    return abs(a % 30 - b % 30) + abs(a // 30 - b // 30) == 1


@dataclass
class Board:
    frame: int
    cadence: int
    cells: str
    floor: int
    food: int
    charge: int
    player: int
    flowers: frozenset
    terrain: str
    image: bytes | None


def board(frame, cadence, cells, hud, image=None):
    if (type(frame) is not int or type(cadence) is not int or cadence <= 0
            or not hud or any(type(hud.get(k)) is not int for k in ('floor', 'nutrients', 'battery', 'score'))
            or hud['score'] != hud['floor'] * hud['nutrients'] or hud['floor'] < 1 or hud['nutrients'] < 1
            or not 0 < hud['battery'] <= 50 or len(cells) != 600 or set(cells) - set('#.@bf>')
            or cells.count('@') != 1 or cells.count('>') != 1):
        return None
    return Board(frame, cadence, cells, hud['floor'], hud['nutrients'], hud['battery'], cells.index('@'),
                 frozenset(i for i, c in enumerate(cells) if c == 'f'),
                 cells.replace('f', '.').replace('@', '.'), image)


class FlowerMotion:
    def __init__(self, folder=None):
        self.folder = folder
        self.last = None
        self.origins = {}
        self.cases = Counter()
        self.expected = 0.
        self.examples = {}

    def observe(self, current):
        previous, self.last = self.last, current
        if (previous is None or current is None or previous.cadence != current.cadence
                or current.frame != previous.frame + current.cadence
                or current.terrain != previous.terrain or current.floor != previous.floor
                or current.food != previous.food):
            self.origins = {}
            return
        if current.cells == previous.cells and current.charge == previous.charge:
            return
        if (previous.charge - current.charge != 1 or len(current.flowers) != len(previous.flowers)
                or (current.player != previous.player and not adjacent(current.player, previous.player))):
            self.origins = {}
            return
        origins = {}
        for middle in sorted(previous.flowers):
            next_tiles = [f for f in current.flowers if f == middle or adjacent(f, middle)]
            if len(next_tiles) != 1:
                continue
            end, = next_tiles
            if end == middle or sum(f == end or adjacent(f, end) for f in previous.flowers) != 1:
                continue
            exits = [tile for tile in (middle - 30, middle + 30, middle - 1, middle + 1)
                     if 0 <= tile < 600 and adjacent(tile, middle) and previous.terrain[tile] == '.'
                     and tile != current.player and tile not in previous.flowers]
            if end not in exits:
                continue
            self.cases['measured_steps'] += 1
            origins[end] = (middle, previous)
            if middle not in self.origins or len(exits) < 2:
                continue
            start, first_board = self.origins[middle]
            straight = 2 * middle - start
            if straight not in exits:
                continue
            self.cases['straight_available'] += 1
            self.expected += 1 / len(exits)
            kind = 'continued' if end == straight else 'turned'
            self.cases[kind] += 1
            if self.folder is not None and kind not in self.examples:
                pictures = []
                for sample in (first_board, previous, current):
                    digest = sha256(sample.image).hexdigest()
                    name = f'motion-{sample.frame}-{digest[:12]}.jpg'
                    (self.folder / name).write_bytes(sample.image)
                    pictures.append(dict(frame=sample.frame, file=name, sha256=digest))
                self.examples[kind] = dict(tiles=[start, middle, end], open_exits=exits, pictures=pictures)
        self.origins = origins

    def summary(self):
        return {**{key: self.cases[key] for key in ('measured_steps', 'straight_available', 'continued', 'turned')},
                'expected_straight_under_uniform_choice': self.expected, 'examples': self.examples}
