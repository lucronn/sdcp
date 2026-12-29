"""Exercise the actual disc reader and search on newly drawn legal continuations."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from random import Random
from types import SimpleNamespace

from PIL import Image, ImageDraw


START = "." * 27 + "WB" + "." * 6 + "BW" + "." * 27
FACES = {"B": (31, 34, 45), "W": (247, 246, 238)}
SURFACES = ((35, 142, 94), (47, 117, 168), (139, 70, 146), (26, 131, 142))
MARKERS = ((244, 80, 75), (248, 164, 36), (221, 45, 127), (238, 105, 25))
WAIT = "skip", {}


def render(layout, position, marker=None, damage=False):
    cell, left, top, surface, accent, quality = layout
    image = Image.new("RGB", (512, 416), (27, 27, 33))
    draw = ImageDraw.Draw(image)
    for index, piece in enumerate(position):
        row, column = divmod(index, 8)
        x, y = left + column * cell, top + row * cell
        draw.rectangle((x, y, x + cell - 1, y + cell - 1), fill=surface)
        x += cell // 2
        y += cell // 2
        if piece != ".":
            r = round(.39 * cell)
            draw.ellipse((x-r, y-r, x+r, y+r), fill=FACES[piece])
        if index == marker:
            if damage:
                draw.rectangle((x, y - cell // 2, x + cell // 2 - 1, y), fill=surface)
            r = round(.145 * cell)
            draw.ellipse((x-r, y-r, x+r, y+r), fill=accent)
    output = BytesIO()
    image.save(output, format="JPEG", quality=quality)
    return output.getvalue()


def observation(jpeg, frame):
    return SimpleNamespace(info=dict(width=512, height=416), frame=frame, image=jpeg,
                           held=dict(keys=[], buttons=[]),
                           frames=[(n / 20, jpeg) for n in range(frame-3, frame+1)])


def cell_index(point, layout):
    cell, left, top = layout[:3]
    x, y = point["x"] - left, point["y"] - top
    assert 0 <= x < 8*cell and 0 <= y < 8*cell
    assert max(abs(n % cell - cell / 2) for n in (x, y)) <= 3
    return 8 * (y // cell) + x // cell


def case(number, rng, player_type, thumbnail, moves):
    own = "BW"[number % 2]
    rival = "WB"[number % 2]
    player = player_type("black" if own == "B" else "white")
    size = rng.choice((32, 36, 40, 44, 48))
    surface, color = rng.choice(SURFACES), rng.choice(MARKERS)
    layout = (size, rng.randint(14, 490-size*8), rng.randint(10, 402-size*8),
              surface, color, rng.randint(87, 97))
    prefix = sha256()
    frame = 0

    def see(position):
        nonlocal frame
        frame += 4
        jpeg = render(layout, position)
        prefix.update(sha256(jpeg).digest())
        return player.decide(observation(jpeg, frame), thumbnail)

    position = START
    if own == "W":
        assert see(position) == WAIT
    count = rng.randint(2, 10)
    for turn in range(count):
        if own == "B" or turn:
            tool, point = see(position)
            assert tool == "click", (number, turn, position)
            position = moves(position, own)[cell_index(point, layout)]
            assert see(position) == WAIT
        legal = moves(position, rival)
        choices = [i for i, after in legal.items() if moves(after, own)]
        assert choices, (number, turn)
        index = rng.choice(choices)
        before, position = position, legal[index]

    # No bitboards or labels are supplied to the player. Fork its real state
    # after the unmarked prefix, changing only the final camera reading.
    next_moves = moves(position, own)
    flip = next(i for i in range(64) if i != index and position[i] != before[i])
    faults = {
        "missing_flip": position[:flip] + before[flip] + position[flip+1:],
        "missing_disc": position[:index] + "." + position[index+1:],
        "wrong_side": position[:index] + own + position[index+1:],
        "broken_face": position,
    }
    hashes, actions = {}, {}
    for name, board in dict(valid=position, **faults).items():
        jpeg = render(layout, board, index, damage=name == "broken_face")
        hashes[name] = sha256(jpeg).hexdigest()
        fork = deepcopy(player)
        tool, point = fork.decide(observation(jpeg, frame+4), thumbnail)
        target = None
        if tool == "click":
            target = cell_index(point, layout)
            assert fork.decide(observation(jpeg, frame+8), thumbnail) == WAIT
        else:
            assert (tool, point) == WAIT
        actions[name] = target
    return dict(side=own, layout=layout, prefix=prefix.hexdigest(), prefix_turns=frame // 4,
                before=before, reply=index, position=position, legal=sorted(next_moves),
                pictures=hashes, actions=actions)


def run(seed, player_type, thumbnail, moves):
    rng = Random(seed)
    rows = [case(i, rng, player_type, thumbnail, moves) for i in range(24)]
    return dict(seed=seed, cases=rows)
