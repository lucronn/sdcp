"""Independent board reader from the original Flood qualification."""

from collections import deque
from io import BytesIO
from PIL import Image


class Referee:
    # External oracle only. In the seeded upstream game each cell is 32 px;
    # the independent observer locates the first saturated row of the board.
    def __init__(self, jpeg, side, width):
        im = Image.open(BytesIO(jpeg)).convert("RGB")
        self.x = width // 2 - 16 * side
        self.side = side
        lines = []
        for y in range(80, im.height):
            colors = [im.getpixel((self.x + 16 + 32 * c, y)) for c in range(side)]
            if sum(max(p) - min(p) > 85 for p in colors) >= side * 0.85:
                if lines and lines[-1] != y - 1:
                    lines.clear()
                lines.append(y)
                if len(lines) == 7:
                    break
        assert len(lines) == 7
        self.y = lines[0]
        self.palette = []
        for p in self.samples(im):
            if not any(
                max(abs(a - b) for a, b in zip(p, q)) < 36 for q in self.palette
            ):
                self.palette.append(p)
        assert len(self.palette) == 6, (self.palette, self.y)

    def samples(self, image):
        return [
            image.getpixel((self.x + 16 + 32 * c, self.y + 15 + 32 * r))
            for r in range(self.side)
            for c in range(self.side)
        ]

    def board(self, jpeg):
        im = Image.open(BytesIO(jpeg)).convert("RGB")
        board = []
        for p in self.samples(im):
            diffs = [max(abs(a - b) for a, b in zip(p, q)) for q in self.palette]
            if min(diffs) > 35:
                return None
            board.append(diffs.index(min(diffs)))
        return board

    def project(self, board, point):
        c, r = (point["x"] - self.x) // 32, (point["y"] - self.y) // 32
        assert 0 <= c < self.side and 0 <= r < self.side
        new = board[r * self.side + c]
        start = board[0]
        assert new != start
        todo = deque([0])
        mine = {0}
        gain = set()
        while todo:
            i = todo.popleft()
            for j in (i - 1, i + 1, i - self.side, i + self.side):
                if not 0 <= j < len(board) or abs(i % self.side - j % self.side) > 1:
                    continue
                if j not in mine and board[j] == start:
                    mine.add(j)
                    todo.append(j)
                elif board[j] == new:
                    gain.add(j)
        assert gain, ("nonexpanding color", r, c)
        return [new if i in mine else value for i, value in enumerate(board)]
