"""Score 64-move continuations using the frozen player's legal slides and an independent referee."""
import argparse
import atexit
import gzip
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
import tarfile
from time import thread_time_ns
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check import slide

KEYS = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")
SELECTED = HERE.parents[1] / "four-color-memory/four-sampled-colors/recurring-readings"
CASES = ("mac-old-a", "mac-old-b", "vps-old-a")


def archived():
    positions = []
    with tarfile.open(HERE.parent / "earlier-games.tar.xz") as archive:
        for game in CASES:
            rows = [row for line in archive.extractfile(game + "/turns.jsonl")
                    if (row := json.loads(line))["key"] in KEYS and row["board"] is not None]
            for back in (48, 16):
                row = rows[-back]
                positions.append(dict(name=f"{game}-{back}", board=row["board"],
                                      score=row["score"], turn=row["i"]))
    return positions


def spawn(board, generator):
    places = [i for i, tile in enumerate(board) if not tile]
    value = 2 if generator.random() < .9 else 4
    position = places[generator.randrange(len(places))]
    board[position] = value
    return [position, value]


def chooser(package, role):
    book = package / "sdcp-contest.ipynb"
    pin = SELECTED / "release.json" if role == "previous" else HERE / "candidate.json"
    assert sha256(book.read_bytes()).hexdigest() == json.loads(pin.read_bytes())["notebook"]
    scratch = TemporaryDirectory()
    atexit.register(scratch.cleanup)
    source = Path(scratch.name)
    native, = [cell for cell in json.loads(book.read_bytes())["cells"] if cell["id"]=="native-helpers"]
    cells = {}
    for cell in json.loads(book.read_bytes())["cells"]:
        heading, _, body = "".join(cell["source"]).partition("\n")
        if heading.startswith("%%writefile "):
            cells[heading.split()[1]] = body
    for filename, body in cells.items():
        assert Path(filename).name == filename
        (source / filename).write_text(body)
    subprocess.run([sys.executable, "-c", "".join(native["source"]) + "\nassert all(results.values())"], cwd=source, check=True)
    sys.path.insert(0, str(source))
    from merge_board import merge_direction, _engine
    assert _engine() is not None
    return lambda board: merge_direction(tuple(v.bit_length() - 1 if v else 0 for v in board))


def fresh_positions(decide):
    starts = []
    for seed in range(17001, 17009):
        generator = random.Random(seed)
        board = [0] * 16
        spawn(board, generator)
        spawn(board, generator)
        score = 0
        for turn in range(1, 2201):
            direction = decide(board)
            if direction is None:
                raise RuntimeError(f"Seed {seed} ended before its registered position")
            moved, gain = slide(board, KEYS[direction])
            assert moved != board
            spawn(moved, generator)
            board, score = moved, score + gain
            if turn > 250 and board.count(0) <= 3:
                starts.append(dict(name=f"fresh-{seed}", turn=turn, score=score, board=board))
                break
        else:
            raise RuntimeError(f"Seed {seed} never reached its registered position")
    return starts


def continue_game(start, seed, decide, stream, *, limit=64, generator=None):
    board = start["board"].copy()
    if generator is None:
        generator = random.Random(seed)
    gain = 0
    moves = []
    costs = []
    for _ in range(limit):
        start_ns = thread_time_ns()
        direction = decide(board)
        costs.append((thread_time_ns() - start_ns) / 1e6)
        if direction is None:
            assert all(slide(board, key)[0] == board for key in KEYS)
            break
        key = KEYS[direction]
        moved, points = slide(board, key)
        assert moved != board
        where = spawn(moved, generator)
        moves.append(dict(board=board, key=key, gain=points, spawn=where))
        board = moved
        gain += points
        if max(board) >= 2048:
            break
    win = max(board) >= 2048
    alive = win or any(slide(board, key)[0] != board for key in KEYS)
    info = dict(start=start["name"], seed=seed, moves=len(moves), gain=gain,
                win=win, survived=alive, maximum=max(board))
    stream.write(json.dumps(dict(result=info, moves=moves, final=board), separators=(",", ":")) + "\n")
    return info, costs


def worker(role, package, out):
    decide = chooser(package, role)
    starts = out / "fresh-starts.json"
    if role == "previous":
        starts.write_text(json.dumps(fresh_positions(decide), indent=2) + "\n")
    sections = {}
    with gzip.open(out / (role + "-moves.jsonl.gz"), "wt") as stream:
        for name, cases, seeds in (("archived", archived(), range(16)),
                                   ("fresh", json.loads(starts.read_bytes()), range(101,105))):
            games, costs = [], []
            for case in cases:
                for seed in seeds:
                    info, times = continue_game(case, seed, decide, stream)
                    games.append(info)
                    costs.extend(times)
            sections[name] = dict(games=games, continuations=len(games),
                                  survived=sum(g["survived"] for g in games), wins=sum(g["win"] for g in games),
                                  points=sum(g["gain"] for g in games), median_cpu_ms=median(costs),
                                  p95_cpu_ms=sorted(costs)[ceil(len(costs)*.95)-1], max_cpu_ms=max(costs))
    (out / (role + ".json")).write_text(json.dumps(sections, indent=2) + "\n")
    print(role, {name:{k:v for k,v in rec.items() if k!="games"} for name,rec in sections.items()}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("previous","trial"))
    parser.add_argument("package", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    worker(args.role, args.package.resolve(), args.out.resolve())
