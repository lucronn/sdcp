"""Reconcile every complete-game decision against the slide rules and its seed."""
import gzip
import json
from pathlib import Path
import random
from statistics import median
import sys

from panel import KEYS, slide


def next_tile(board, rng):
    value = 2 if rng.random() < 0.9 else 4
    free = [idx for idx, tile in enumerate(board) if tile == 0]
    cell = free[rng.randrange(len(free))]
    board[cell] = value
    return [cell, value]


def check(folder, role):
    report = json.loads((folder / (role + ".json")).read_bytes())
    records = []
    with gzip.open(folder / (role + "-moves.jsonl.gz"), "rt") as stream:
        for seed, line in zip(range(64001, 64017), stream, strict=True):
            run = json.loads(line)
            rng = random.Random(seed)
            board = [0] * 16
            next_tile(board, rng)
            next_tile(board, rng)
            points = 0
            for turn in run["moves"]:
                assert turn["board"] == board and max(board) < 2048
                moved, gain = slide(board, turn["key"])
                assert moved != board and turn["gain"] == gain
                assert turn["spawn"] == next_tile(moved, rng)
                assert sum(moved) == sum(board) + turn["spawn"][1]
                points += gain
                board = moved
            win = max(board) >= 2048
            alive = win or any(slide(board, key)[0] != board for key in KEYS)
            count = len(run["moves"])
            assert count <= 2400 and (count == 2400 or win or not alive)
            result = dict(start=f"opening-{seed}", seed=seed, moves=count, gain=points,
                          win=win, survived=alive, maximum=max(board))
            assert run["result"] == result and run["final"] == board
            records.append(result)
    assert records == report["games"]
    assert sum(row["win"] for row in records) == report["wins"]
    assert sum(row["gain"] for row in records) == report["points"]
    return dict(**report, moves=sum(r["moves"] for r in records),
                median_moves=median(r["moves"] for r in records))


def compare(mac, ubuntu):
    hosts = {name: {role: check(folder, role) for role in ("previous", "trial")}
             for name, folder in (("mac", mac), ("ubuntu", ubuntu))}
    differences = {}
    for role in ("previous", "trial"):
        name = role + "-moves.jsonl.gz"
        mismatches = []
        with gzip.open(mac / name, "rb") as a, gzip.open(ubuntu / name, "rb") as b:
            for left, right in zip(a, b, strict=True):
                first, second = json.loads(left), json.loads(right)
                assert first["result"]["seed"] == second["result"]["seed"]
                if first == second:
                    continue
                for number, (u, v) in enumerate(zip(first["moves"], second["moves"]), start=1):
                    if u != v:
                        assert u["board"] == v["board"]
                        mismatches.append(dict(seed=first["result"]["seed"], move=number,
                                               board=u["board"], mac=u["key"], ubuntu=v["key"]))
                        break
                else:
                    raise ValueError("Different terminal results after the same moves")
        differences[role] = mismatches
    hosts["different_traces_across_hosts"] = differences
    return hosts


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
