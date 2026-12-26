"""Follow each original crate across the pictured pushes, including the verified final goal."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from results import HERE, read
from score import near_point, photograph


def follow(folder, *, confirm_win_text=None):
    with TemporaryDirectory() as tmp, tarfile.open(folder / "game.tar.gz") as archive:
        archive.extractall(tmp, filter="data")
        root = Path(tmp)
        turns = list(map(json.loads, (root / "turns.jsonl").read_bytes().splitlines()))
        pictures = {
            round(t * 20): k
            for row in read(root / "pictures.json")
            for t, k in row["recent"]
        }

        @lru_cache(maxsize=128)
        def picture(key):
            return photograph(root / "pictures" / (key + ".jpg"), key, confirm_win_text=confirm_win_text)

        first = picture(pictures[1])
        paths = [[list(cell)] for cell in sorted(first["gold"] + first["green"])]
        order = []
        prev = first
        for tick, key in pictures.items():
            curr = picture(key)
            if curr.get("won"):
                # The independent scorer verifies that the last arrow moved
                # the remaining crate onto the sole uncovered goal.
                win = read(folder / "score.json")["win"]
                assert win["frame"] == tick and len(prev["goals"]) == 1
                cells = prev["green"] + prev["goals"]
            else:
                cells = curr["gold"] + curr["green"]
            removed = [
                i
                for i, path in enumerate(paths)
                if not any(near_point(path[-1], q) for q in cells)
            ]
            added = [q for q in cells if not any(near_point(q, p[-1]) for p in paths)]
            assert len(removed) == len(added) <= 1
            if added:
                i = removed[0]
                paths[i].append(list(added[0]))
                order.append(dict(frame=tick, crate=i + 1, picture=key))
            if curr.get("won"):
                break
            prev = curr
        return paths, order, turns


def analyze():
    out = {}
    scores = read(HERE / "results.json")["boards"]
    for i in (1, 2):
        parent = (
            HERE.parent / "goal-check/board-1-trial"
            if i == 1
            else HERE / "board-2-installed"
        )
        a, b = follow(parent), follow(HERE / f"board-{i}-trial")
        assert len(a[0]) == len(b[0])
        same = all(
            len(x) == len(y) and all(near_point(p, q) for p, q in zip(x, y))
            for x, y in zip(a[0], b[0])
        )
        for k, r in (("installed", a), ("trial", b)):
            assert len(r[1]) == scores[str(i)][k]["pushes"]
        divergence = None
        for x, y in zip(a[2], b[2], strict=True):
            if (x["tool"], x["params"]) != (y["tool"], y["params"]):
                divergence = dict(
                    frame=x["frame"],
                    installed=[x["tool"], x["params"]],
                    trial=[y["tool"], y["params"]],
                    same_picture=x["image_sha256"] == y["image_sha256"],
                )
                break
        out[str(i)] = dict(
            same_crate_paths=same,
            first_different_control=divergence,
            installed=dict(paths=a[0], pushes=a[1]),
            trial=dict(paths=b[0], pushes=b[1]),
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = analyze()
    if parser.parse_args().check:
        assert result == read(HERE / "routes.json")
    print(json.dumps(result, indent=2))
