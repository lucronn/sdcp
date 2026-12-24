"""Build a reproducible tactical test without importing either participant."""
from functools import lru_cache
import json
from pathlib import Path
from random import Random
import sys

WIDTH, HEIGHT = 7, 6
EMPTY = ('',) * WIDTH


def drops(board):
    return [col for col in range(WIDTH) if len(board[col]) < HEIGHT]


def place(board, col, disc):
    return board[:col] + (board[col] + disc,) + board[col+1:]


def connects(board, col):
    row = len(board[col]) - 1
    disc = board[col][row]
    for dx, dy in ((0,1),(1,0),(1,1),(1,-1)):
        length = 1
        for direction in (-1, 1):
            x, y = col + direction*dx, row + direction*dy
            while 0 <= x < WIDTH and 0 <= y < len(board[x]) and board[x][y] == disc:
                length += 1
                x += direction*dx
                y += direction*dy
        if length >= 4:
            return True
    return False


def other(disc):
    return 'O' if disc == 'X' else 'X'


def immediate(board, side):
    return any(connects(place(board, col, side), col) for col in drops(board))


def values(board):
    @lru_cache(maxsize=None)
    def best(position, side):
        children = [(col, place(position,col,side)) for col in drops(position)]
        if not children:
            return 0
        if any(connects(child,col) for col,child in children):
            return 1
        score = -1
        for _, child in children:
            score = max(score, -best(child,other(side)))
            if score == 1:
                break
        return score
    result = {}
    for col in drops(board):
        child = place(board,col,'X')
        result[col] = 1 if connects(child,col) else -best(child,'O')
    best.cache_clear()
    return result


def reachable(rng, holes):
    history, board = [], EMPTY
    for turn in range(WIDTH*HEIGHT-holes):
        side = 'XO'[turn%2]
        options = drops(board)
        rng.shuffle(options)
        for col in options:
            candidate = place(board,col,side)
            if not connects(candidate,col):
                break
        else:
            return None
        board = candidate
        history.append(col)
    return board, history


def sample(seed=2026122404, holes_counts=(8,10,12), per_group=16):
    rng = Random(seed)
    cases, used = [], set()
    for holes in holes_counts:
        attempts = 0
        group = 0
        while group < per_group:
            attempts += 1
            generated = reachable(rng,holes)
            if generated is None:
                continue
            board, history = generated
            if board in used or immediate(board,'X') or immediate(board,'O'):
                continue
            safe = [col for col in drops(board) if not immediate(place(board,col,'X'),'O')]
            if len(safe) < 2:
                continue
            scores = values(board)
            if len({scores[c] for c in safe}) < 2:
                continue
            used.add(board)
            cases.append(dict(holes=holes,board=board,history=history,scores=scores,draw=attempts))
            group += 1
    return dict(seed=seed, cases=cases)


if __name__ == '__main__':
    Path(sys.argv[1]).write_text(json.dumps(sample(),indent=2)+'\n')
