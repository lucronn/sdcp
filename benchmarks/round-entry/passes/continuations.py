"""Play to forced passes with legal random opponents, then vary just the reply packet."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from runpy import run_path
import sys


HERE = Path(__file__).resolve().parent
PICTURES = run_path(str(HERE.parent / "marked/positions.py"))
WAIT = ("skip", {})


def new_game(side):
    color, enemy = ("black", "white") if side == "B" else ("white", "black")
    order = "first" if side == "B" else "second"
    game = agent.UnfamiliarGame()
    game.configure(f"Click an empty square to trap a line of {enemy} discs between two {color} discs. "
                   "Trapped discs flip. Turns with no moves pass automatically.",
                   f"You play {color} {order} against the {enemy} computer player. Finish with more discs.")
    assert game.discs.side == color
    return game


def packet(jpeg, tick, previous):
    obs = PICTURES["observation"](jpeg, tick)
    obs.info.update(grid_frames=4, fps=20)
    obs.program = []
    obs.program_left_s = 0
    obs.elapsed_s = tick / 20
    obs.last_action = (dict(tool=previous, ok=True, frame=tick, run_frame=tick - 3,
                            received_frame=tick - 2) if previous else {})
    return obs


def respond(game, obs, layout):
    tool, point = game.board_move(obs, None)
    if tool == "click":
        return PICTURES["cell_index"](point, layout)
    assert (tool, point) == WAIT
    return None


def trial(game, layout, side, previous, target, after, tick, prefix, choices):
    def replace(index, piece):
        return after[:index] + piece + after[index + 1:]

    flip = next(i for i in range(64) if i != target and previous[i] != after[i])
    cases = dict(valid=after, missing_flip=replace(flip, previous[flip]),
                 missing_disc=replace(target, "."), damaged=after, refused=after)
    replies, hashes = {}, {}
    for kind, position in cases.items():
        fork = deepcopy(game)
        jpeg = PICTURES["render"](layout, position, target, damage=kind == "damaged")
        hashes[kind] = sha256(jpeg).hexdigest()
        obs = packet(jpeg, tick, "click")
        if kind == "refused":
            obs.last_action["ok"] = False
        result = respond(fork, obs, layout)
        replies[kind] = result
        assert respond(fork, packet(jpeg, tick + 4, "click" if result is not None else "skip"), layout) is None
    return dict(side=side, layout=layout, prefix=prefix.hexdigest(), frame=tick,
                before=previous, target=target, after=after, legal=sorted(choices),
                pictures=hashes, actions=replies)


def play(rng, own, moves):
    rival = "W" if own == "B" else "B"
    width = rng.choice((32, 36, 40, 44, 48))
    layout = (width, rng.randint(14, 490 - width * 8), rng.randint(10, 402 - width * 8),
              rng.choice(PICTURES["SURFACES"]), rng.choice(PICTURES["MARKERS"]), rng.randint(88, 97))
    position = PICTURES["START"]
    game = new_game(own)
    tick = 0
    prefix = sha256()
    last = None

    def show(board):
        nonlocal tick, last
        tick += 4
        jpeg = PICTURES["render"](layout, board)
        prefix.update(sha256(jpeg).digest())
        choice = respond(game, packet(jpeg, tick, last), layout)
        last = "click" if choice is not None else "skip"
        return choice

    turn = "B"
    if own == "W":
        assert show(position) is None
    while True:
        available = moves(position, turn)
        if not available:
            turn = "B" if turn == "W" else "W"
            if not moves(position, turn):
                return None
            continue
        if turn == rival:
            position = rng.choice(list(available.values()))
            turn = own
            continue
        target = show(position)
        assert target in available, (tick, own, position, target)
        after = available[target]
        if not moves(after, rival) and moves(after, own):
            return trial(game, layout, own, position, target, after, tick + 4, prefix, moves(after, own))
        assert show(after) is None
        position, turn = after, rival


def test(seed, moves, count):
    rng = Random(seed)
    rows, attempts = [], 0
    while len(rows) < count:
        attempts += 1
        if attempts > 12 * count:
            raise ValueError("Too few games reached a forced pass")
        side = "BW"[len(rows) % 2]
        row = play(rng, side, moves)
        if row:
            rows.append(row)
            print(len(rows), side, row["frame"], row["actions"], flush=True)
    return dict(seed=seed, games=attempts, cases=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit", "benchmarks", "output"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("--seed", type=int, required=True)
    cli.add_argument("--count", type=int, default=24)
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    import disc_board

    assert disc_board.native_chooser() is not None
    moves = run_path(str(args.benchmarks / "disc-placement/assess.py"))["moves"]
    result = test(args.seed, moves, args.count)
    result["modules"] = {name: sha256((args.modules / name).read_bytes()).hexdigest()
                         for name in ("agent.py", "disc_board.py")}
    with args.output.open("x") as output:
        print(json.dumps(result, indent=2), file=output)
