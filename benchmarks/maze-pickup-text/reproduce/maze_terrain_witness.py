from PIL import ImageChops
from agent import DUNGEON_WIDTH, DUNGEON_HEIGHT, DungeonReadings, dungeon_scene


class MazeTerrain:
    """Check apparent new walls against recently observed terrain and a visible pickup message."""

    def __init__(self):
        self.room = self.frame = self.counters = None
        self.board = None
        self.older = self.latest = ''
        self.pickup = None
        self.covered = {}
        self.changes = []

    @staticmethod
    def window(board, index):
        y, x = divmod(index, DUNGEON_WIDTH)
        left, right = max(0, x - 2), min(DUNGEON_WIDTH, x + 3)
        return board.crop((left * 24, y * 24, right * 24, (y + 1) * 24)), (x - left) * 24

    @staticmethod
    def lettering(clean, current, column):
        """Require new bright strokes across several tiles and an intact exposed surface."""
        delta = ImageChops.difference(clean, current)
        dr, dg, db = delta.split()
        magnitude = ImageChops.lighter(ImageChops.lighter(dr, dg), db)
        center = magnitude.crop((column, 0, column + 24, 24)).tobytes()
        strong = center.translate(bytes([0] * 31 + [1] * 225))
        rows = [y for y in range(24) if strong[y*24:(y+1)*24].count(1) >= 2]
        if not rows or rows[-1] - rows[0] >= 9:
            return False
        top, bottom = max(0, rows[0] - 3), min(24, rows[-1] + 4)
        exposed = center[:top * 24] + center[bottom * 24:]
        if not exposed or sum(exposed) > 3 * len(exposed) or sum(v > 14 for v in exposed) * 25 > len(exposed):
            return False
        r, g, b = current.split()
        low = ImageChops.darker(ImageChops.darker(r, g), b)
        high = ImageChops.lighter(ImageChops.lighter(r, g), b)
        r, g, b = clean.split()
        prior = ImageChops.darker(ImageChops.darker(r, g), b)
        bounds = (0, top, current.width, bottom)
        brightness = low.crop(bounds).tobytes()
        spread = ImageChops.subtract(high, low).crop(bounds).tobytes()
        gain = ImageChops.subtract(low, prior).crop(bounds).tobytes()
        counts = [0] * (current.width // 24)
        for i, (value, chroma, increase) in enumerate(zip(brightness, spread, gain)):
            if value >= 110 and chroma <= 65 and increase >= 35:
                counts[i % current.width // 24] += 1
        return counts[column // 24] >= 3 and sum(n >= 3 for n in counts) >= 3 and sum(counts) >= 16

    def resolve(self, view, cells, hud, frame, cadence, receipt):
        self.changes = []
        floor, charge, food = (hud.get(k) for k in ('floor', 'battery', 'nutrients'))
        valid = (view is not None and type(frame) is int and type(cadence) is int and cadence > 0
                 and isinstance(receipt, dict) and receipt.get('ok') is True and receipt.get('frame') == frame
                 and not any(receipt.get(k) for k in ('error', 'notice', 'dropped', 'replaced'))
                 and type(receipt.get('run_frame')) is int and type(receipt.get('received_frame')) is int
                 and frame - cadence <= receipt['run_frame'] <= receipt['received_frame'] <= frame
                 and all(type(v) is int for v in (floor, charge, food)) and floor > 0 and food > 0
                 and 0 < charge <= 50 and hud.get('score') == floor * food)
        text = ''.join(cells)
        if not valid or len(text) != DUNGEON_WIDTH * DUNGEON_HEIGHT or text.count('@') != 1 or text.count('>') != 1:
            self.__init__()
            return cells
        size, board = view
        room = (size, floor, text.index('>'), cadence)
        contiguous = self.room == room and frame == self.frame + cadence and food >= self.counters[1]
        if not contiguous:
            self.__init__()
        elif charge > self.counters[0] or food > self.counters[1]:
            self.pickup = frame

        result = cells
        retained = {}
        recent_pickup = self.pickup is not None and frame - self.pickup <= 2 * cadence
        if self.older and (recent_pickup or self.covered):
            suspects = [i for i, c in enumerate(text) if c == '#' and
                        (i in self.covered or recent_pickup and self.older[i] == self.latest[i] == '.')]
            if suspects and sum((a == '#') != (b == '#') for a, b in zip(text, self.latest)) <= 8:
                for i in suspects:
                    if i in self.covered:
                        clean, reference = self.covered[i]
                        if frame - reference > 8 * cadence:
                            continue
                    else:
                        clean, _ = self.window(self.board, i)
                        reference = self.frame
                    current, column = self.window(board, i)
                    if self.lettering(clean, current, column):
                        if result is cells:
                            result = list(cells)
                        result[i] = '.'
                        retained[i] = clean, reference
                        self.changes.append(dict(index=i, reference_frame=reference, raw='#', value='.'))
        self.covered = retained
        self.older, self.latest = self.latest, text
        self.room, self.frame, self.counters, self.board = room, frame, (charge, food), board
        return result
class WitnessReadings(DungeonReadings):
    def __init__(self):
        super().__init__()
        self.terrain = MazeTerrain()
        self.terrain_view = None

    def normalize(self, image, size, crop, *, packed=None):
        board = super().normalize(image, size, crop, packed=packed)
        self.terrain_view = image.size, board
        return board

    def observe(self, jpeg, frame, cadence, receipt):
        self.terrain_view = None
        cells, hud = dungeon_scene(jpeg, self)
        cells = self.terrain.resolve(self.terrain_view, cells, hud, frame, cadence, receipt)
        return cells, hud
