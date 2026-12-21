"""Check the organizer runs chosen after the ten-board route comparison."""

import argparse
from hashlib import sha256
import json
import tarfile

from results import HERE, read, score
from routes import follow


def expected_chain(rows, route):
    crates = sorted(
        (x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in "$*"
    )
    owners = {cell: i + 1 for i, cell in enumerate(crates)}
    steps = []
    for x, y, dx, dy in route:
        crate = owners.pop((x, y))
        owners[x + dx, y + dy] = crate
        steps.append((crate, dx, dy))
    return steps


def witnessed(folder):
    paths, order, _ = follow(folder)
    index = [0] * len(paths)
    steps = []
    for move in order:
        crate = move["crate"]
        i = crate - 1
        j = index[i]
        diff = [end - start for start, end in zip(paths[i][j], paths[i][j + 1])]
        directions = [1 if d > 4 else -1 if d < -4 else 0 for d in diff]
        assert sum(abs(d) for d in directions) == 1
        steps.append((crate, *directions))
        index[i] += 1
    return steps


def report():
    cases = read(HERE / "transfer.json")
    largest = max(
        v["walks_saved"] for v in cases.values() if v["walks_saved"] is not None
    )
    assert cases["6"]["walks_saved"] == largest
    opening = read(HERE / "openings/maps.json")["6"]
    source = read(HERE / "fixture-6.json")["games"]["original"]["files"]
    assert source["constants.js"] == opening["constants_sha256"]
    with tarfile.open(HERE / "board-6-source.tar.gz") as arc:
        assert set(arc.getnames()) == set(source)
        for name, digest in source.items():
            assert sha256(arc.extractfile(name).read()).hexdigest() == digest
    out = {}
    for role in ("installed", "trial"):
        folder = HERE / ("board-6-" + role)
        actual = score(folder, read(HERE / "identity.json")[role])
        planned = cases["6"][role]
        chain = expected_chain(opening["rows"], planned["route"])
        out[role] = dict(
            **actual,
            planned_walks=planned["walks"],
            planned_pushes=planned["pushes"],
            pictured_pushes_match_plan=witnessed(folder) == chain,
        )
    left, right = out["installed"], out["trial"]
    assert left["first"] == right["first"] and left["seed"] == right["seed"]
    out["walks_saved"] = left["walks"] - right["walks"]
    out["seconds_saved"] = (
        round(left["win_s"] - right["win_s"], 2)
        if None not in (left["win_s"], right["win_s"])
        else None
    )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = report()
    if args.check:
        assert result == read(HERE / "demonstration.json")
    print(json.dumps(result, indent=2))
