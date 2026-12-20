"""Locate the first changed landing independently of how fast either player gets there."""

import json
import sys
from pathlib import Path
from functools import lru_cache

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import contents, history, separated
from measure import board


def recorded_piles(archive, game):
    files = contents(archive)
    ticks = history(files)
    clears = {c["frame"]: len(c["rows"]) for c in game["clears"]}
    removed = 0
    piles = {}

    @lru_cache(maxsize=None)
    def cells(key):
        return board(files["pictures/" + key + ".jpg"], [848, 720])[0]

    for frame, key in sorted(ticks.items()):
        if game["game_over"] and frame >= game["game_over"]["frame"]:
            break
        removed += clears.get(frame, 0) * 10
        pile = separated(cells(key))
        if not pile or (len(pile) + removed) % 4:
            continue
        pieces = (len(pile) + removed) // 4
        if pieces in piles:
            assert piles[pieces]["pile"] == pile, pieces
            continue
        holes = sum(
            (r, c) not in pile and any((y, c) in pile for y in range(r))
            for r in range(20)
            for c in range(10)
        )
        piles[pieces] = dict(pile=pile, frame=frame, picture=key, holes=holes)
    return piles


def compare_landings(first, second):
    same = []
    piece = 1
    while piece in first and piece in second:
        a, b = first[piece], second[piece]
        if a["pile"] != b["pile"]:

            def difference(here, other):
                return {k: here[k] for k in ("frame", "picture", "holes")} | {
                    "cells_only_here": sorted(here["pile"] - other["pile"])
                }

            return dict(
                same_prior_landings=same,
                first_different_piece=piece,
                previous=difference(a, b),
                candidate=difference(b, a),
            )
        same.append([piece, a["frame"], b["frame"]])
        piece += 1
    return dict(same_prior_landings=same, first_different_piece=None)


if __name__ == "__main__":

    source = json.loads((HERE / "confirmed.json").read_bytes())
    results = {}
    for host in ("mac", "linux"):
        games = source["games"][host]
        prev = (
            HERE
            / ("initial" if host == "mac" else "unseen")
            / (host + "-previous.tar.xz")
        )
        trial = HERE / "confirmed" / (host + "-candidate.tar.xz")
        results[host] = compare_landings(
            recorded_piles(prev, games["previous"]),
            recorded_piles(trial, games["candidate"]),
        )
    print(json.dumps(results, indent=2))
