"""Replay the ordinary purchase receipt method using full, archived pictures."""


from io import BytesIO

from PIL import Image

from archive import cave_ink
from cave_practice_digits import cave_number


CAVE_SITE = {'site': 0x8c00008c1030cc7c78fcfcf9fcfce1dcfcc185fcc000fc00000000000000}


CAVE_RECIPES = {
    'power': 0x780000fc0000c000e084fdff8dff8d8dfd8d8df98ffdf18dfcf085000000000000,
    'smelter': 0xf80000e80000ccf878fdfffcfffffe4ffffe0ffffcfffff8fcfff8000000}


def cave_tooltip(image, point, offset, samples):
    # The tooltip follows the cursor. Search a small border around the letter
    # sample to tolerate rounding when the game surface is scaled to the window.
    x, y = point[0] + offset[0], point[1] + offset[1]
    ink = cave_ink(image.crop((x - 2, y - 2, x + 26, y + 13))).convert('1')
    patches = [int.from_bytes(ink.crop((i, j, i + 24, j + 11)).tobytes(), 'big')
               for i in range(5) for j in range(5)]
    ranked = sorted((min((bits ^ p).bit_count() for p in patches), word) for word, bits in samples.items())
    if ranked[0][0] <= 36 and (len(ranked) == 1 or ranked[1][0] - ranked[0][0] >= 8):
        return ranked[0][1]
    return None


def applied(receipt, tool, start, frame):
    ran, received = receipt.get('run_frame'), receipt.get('received_frame')
    return (receipt.get('tool') == tool and receipt.get('ok') is True and receipt.get('frame') == frame
            and receipt.get('error') is None and not any(receipt.get(k) for k in ('dropped', 'replaced', 'notice'))
            and type(ran) is int and type(received) is int and start < ran <= received <= frame)


def cave_image(jpeg, *, bands=True):
    with Image.open(BytesIO(jpeg)) as frame:
        frame.draft("RGB", (480, 270))
        image = frame.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)
    return image


def read_scene(jpeg):
    image = cave_image(jpeg)
    hud = cave_ink(image.crop((0, 498, 960, 526)))
    battle = all(hud.crop((x, 0, x + 62, hud.height)).histogram()[255] >= 90 for x in (14, 337, 656))
    return ("battle" if battle else "unknown"), image, hud


class BuildReadback:
    def __init__(self):
        self.pending = None
        self.last_observation = None

    def read_picture(self, packet, reply):
        scene, board, hud = read_scene(packet["image"])
        return scene, self.observe(packet, reply, scene, image=board, hud=hud)

    def observe(self, packet, reply, screen, *, image=None, hud=None):
        frame, now = packet['frame'], packet['elapsed_s']
        prior = packet.get('last_action') or {}
        tool, args = reply.get('tool'), reply.get('params') or {}
        pending = self.pending
        cadence = packet.get('grid_frames')
        previous = self.last_observation
        self.last_observation = (frame, now, cadence)
        if pending:
            expected = 'skip' if 'applied_frame' in pending else 'press_key'
            if (screen != 'battle' or type(cadence) is not int or cadence <= 0
                    or cadence != previous[2] or frame != previous[0] + cadence
                    or now <= previous[1] or now - pending['seconds'] > 1.6
                    or not applied(prior, expected, previous[0], frame)):
                self.pending = pending = None
        offer = screen == 'battle' and tool == 'press_key' and args.get('key') == 'q'
        if not (offer or pending):
            return {}
        if image is None:
            image = cave_image(packet['image'], bands=True)
            hud = cave_ink(image.crop((0, 498, 960, 526)))
        stone = cave_number(hud, 749)
        events = {}
        if pending:
            if 'applied_frame' not in pending:
                pending['applied_frame'] = frame
            if stone == pending['stone'] - pending['cost']:
                events['cave_build_spend'] = dict(pending, observed_frame=frame, stone_after=stone)
                self.pending = None
            elif tool != 'skip':
                self.pending = None
        if offer:
            self.pending = None
            pointer = (packet.get('held') or {}).get('pointer')
            if not isinstance(pointer, (list, tuple)) or len(pointer) != 2 or stone is None:
                return events
            with Image.open(BytesIO(packet['image'])) as full:
                point = (round(pointer[0] * 960 / full.width), round(pointer[1] * 540 / full.height))
            if not cave_tooltip(image, point, (8, 34), CAVE_SITE):
                return events
            recipe = cave_tooltip(image, point, (64, 56), CAVE_RECIPES)
            costs = {'power': (0, 1, 6), 'smelter': (3, 2, 5)}
            if recipe not in costs:
                return events
            energy, iron = (cave_number(hud, x) for x in (123, 416))
            needed_energy, needed_iron, cost = costs[recipe]
            if energy is None or iron is None or energy < needed_energy or iron < needed_iron or stone < cost:
                return events
            self.pending = dict(frame=frame, seconds=now, point=point, recipe=recipe,
                                energy=energy, iron=iron, stone=stone, cost=cost)
            events['cave_build_offer'] = dict(self.pending)
        return events
