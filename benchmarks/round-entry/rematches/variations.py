"""Play rendered gravity boards and check the transition using an external referee."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from time import perf_counter

from PIL import Image, ImageDraw


SIZES = [(600, 420, 63, 56, 48), (720, 480, 208, 64, 58), (840, 560, 181, 60, 72)]
PALETTES = [
    ("#2457aa", "#ad181d", "A new match follows each result."),
    ("#8e244c", "#096149", "The next round automatically starts."),
    ("#2a423c", "#ad5417", "After every result, a new game begins automatically."),
    ("#3a2478", "#006985", "Another round begins after each match."),
]
WAIT = "skip", {}


def picture(size, colors, board, *, shift=0):
    w, h, left, top, pitch = size
    left += shift
    image = Image.new("RGB", (w, h), "#edf0ec")
    draw = ImageDraw.Draw(image)
    for x in range(8):
        u = left + x * pitch
        draw.line((u, top, u, top + 6 * pitch), "#242427", width=3)
    for y in range(7):
        v = top + y * pitch
        draw.line((left, v, left + 7 * pitch, v), "#242427", width=3)
    for (x, y), side in board.items():
        u = left + x * pitch
        v = top + (5 - y) * pitch
        margin = pitch // 8
        draw.ellipse((u + margin, v + margin, u + pitch - margin, v + pitch - margin), colors[side])
    stream = BytesIO()
    image.save(stream, "JPEG", quality=88)
    return stream.getvalue()


def has_line(board, side):
    for x, y in board:
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            if all(board.get((x + i * dx, y + i * dy)) == side for i in range(4)):
                return True
    return False


def place(board, column, side):
    y = next(row for row in range(6) if (column, row) not in board)
    board[column, y] = side


class Match:
    def __init__(self, size, colors, rule):
        self.size, self.colors = size, colors
        self.info = dict(width=size[0], height=size[1], fps=20, grid_frames=4,
                         description="You move first. Line up four discs vertically, horizontally or diagonally.",
                         controls="Click a column to drop a disc into its lowest empty space. " + rule,
                         max_steps=200, max_keys=8, watchdog_frames=200)
        self.player = agent.Agent()
        self.frame = 0
        self.previous = None
        self.pointer = None

    def send(self, board, shift=0):
        self.frame += 4
        stamp = self.frame
        jpeg = picture(self.size, self.colors, board, shift=shift)
        receipt, buttons, program = {}, [], []
        if self.previous:
            tool, params = self.previous
            receipt = dict(tool=tool, ok=True, error=None, frame=stamp, received_frame=stamp-2,
                           run_frame=stamp-2, wall_latency_s=0.05)
            if tool == "click":
                self.pointer = [params["x"], params["y"]]
                buttons = ["left"]
                program = [dict(**params, start_frame=stamp, end_frame=stamp+2, keys=[], buttons=buttons)]
        obs = Observation(image=jpeg, frame=stamp, elapsed_s=stamp/20,
                          frames=[(tick/20, jpeg) for tick in range(stamp-3, stamp+1)],
                          held=dict(keys=[], buttons=buttons, pointer=self.pointer),
                          info=dict(self.info, remaining_s=30-stamp/20), last_action=receipt,
                          program=program, program_left_s=0.1 if buttons else 0)
        w, h = self.size[:2]
        catalog = tools(w, h)
        start = perf_counter()
        reply = self.player.step(obs, catalog)
        elapsed = perf_counter() - start
        assert elapsed < 0.2, (self.size, stamp, elapsed)
        self.previous = reply.tool, validate(reply.tool, reply.params, w, h)
        return self.previous

    def column(self, reply):
        tool, point = reply
        assert tool == "click", (self.size, self.frame, reply)
        w, h, left, top, pitch = self.size
        col = (point["x"] - left) // pitch
        assert 0 <= col < 7 and top <= point["y"] < top + 6 * pitch
        assert abs(point["x"] - left - (col + 0.5) * pitch) < pitch / 4
        return col


def match(size, palette):
    player = Match(size, palette[:2], palette[2])
    board, moves = {}, []
    result = dict(view=list(size), colors=list(palette[:2]), rule=palette[2], moves=moves)
    opening = player.send({})
    if opening == WAIT:
        for _ in range(4):
            assert player.send({}) == WAIT
        return dict(result, resumed=None, moved_grid_clicks=None)
    # The opponent fills the leftmost free column. The referee scores the
    # contestant's actual replies and can see the positions it rendered.
    while len(board) < 42:
        column = player.column(opening if not moves else player.send(board))
        assert player.send(board) == WAIT
        place(board, column, 0)
        moves.append(column)
        if has_line(board, 0):
            break
        reply = next(x for x in range(7) if (x, 5) not in board)
        place(board, reply, 1)
        moves.append(reply)
        if has_line(board, 1):
            break
    assert has_line(board, 0) and not has_line(board, 1)
    assert player.send(board) == WAIT
    paired = deepcopy(player)
    assert player.send({}) == WAIT
    opening = player.send({})
    for _ in range(2):
        assert paired.send({}, shift=size[-1] // 3) == WAIT
    if opening == WAIT:
        column = None
    else:
        column = player.column(opening)
        assert moves[0] == column
        assert player.send({}) == WAIT
        assert player.send({}) == WAIT
    return dict(result, resumed=column, moved_grid_clicks=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("modules", "kit", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools, validate

    cases = [match(size, palette) for size in SIZES for palette in PALETTES]
    files = {key: sha256((args.modules / key).read_bytes()).hexdigest() for key in ("agent.py", "column_game.py")}
    with args.output.open("x") as out:
        print(json.dumps(dict(modules=files, cases=cases), indent=2), file=out)
    print(len(cases), "pairs,", sum(row["resumed"] is not None for row in cases), "resumed")
