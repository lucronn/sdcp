"""Read the original and fresh game records, including the whole last chase."""
from argparse import ArgumentParser
import json
from pathlib import Path
import tarfile

from repeat import HERE, replay


def source(host, folder):
    return replay.source(host, folder, HERE)


def game(host, cache):
    rows, card, _, index = source(host, cache)
    label = "ubuntu-nov28-parent" if host == "selected" else host + "-nov28"
    role = "parent" if host == "selected" else "trial"
    record = replay.restore_member(index["pairs"][label]["practice-records.tar.gz"], index, cache)
    with tarfile.open(record) as bundle:
        audit = json.load(bundle.extractfile(role + "/audit.json"))
    assert audit["seed"] == card["seed"] and audit["notebook"] == card["notebook"]
    assert len(rows) == card["replies"] == 1199 and card["receipts"] == 1198
    return rows, card, audit["opening"]


def photo(row):
    board = row.get("maze_tiles") or ""
    at = board.find("@")
    return dict(frame=row["frame"], seconds=row["seconds"], position=at if at >= 0 else None,
                flowers=[n for n, cell in enumerate(board) if cell == "f"],
                jpeg=row["image_sha256"], key=row.get("key"), **row["hud"])


def chase(rows, fork):
    first = rows[fork]
    prev = photo(first)
    moves = [prev]
    assert (prev["floor"], prev["nutrients"], prev["battery"]) == (1, 3, 39)
    pickup = end = None
    entries = []
    floor = 1
    for row in rows[fork + 1:]:
        if not row.get("hud"):
            continue
        view = photo(row)
        if view["battery"] == 0:
            end = view
            break
        if view["floor"] > floor:
            floor = view["floor"]
            entries.append(view)
        if not pickup and floor == 1 and view["battery"] != prev["battery"]:
            if view["nutrients"] == 4:
                step = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}
                assert prev["position"] + step[prev["key"]] in prev["flowers"]
                assert view["position"] == prev["position"]
                assert view["battery"] == min(49, prev["battery"] + 10)
                pickup = view
            else:
                assert view["nutrients"] == 3 and view["battery"] == prev["battery"] - 1
            moves.append(view)
            prev = view
    return dict(turns=len(moves) - 1 if pickup else None, moves=moves, pickup=pickup, entries=entries, end=end)


def check(host, baseline, candidate, prefix):
    old, current, opening = baseline
    rows, card, initial = candidate
    trace = replay.read(HERE / (host + "-trace.json"))
    assert trace["host"] == host and trace["notebook"] == card["notebook"] and trace["matched"] == 1199
    assert current["seed"] == card["seed"]
    assert all(initial[k] == opening[k] for k in opening if host == "ubuntu" or k != "images")
    pairs = list(zip(old, rows, strict=True))
    assert all(a["frame"] == b["frame"] for a, b in pairs)
    split = next(i for i, (a, b) in enumerate(pairs) if (a["tool"], a["params"]) != (b["tool"], b["params"]))
    shared = next((i for i, (a, b) in enumerate(pairs) if a["image_sha256"] != b["image_sha256"]), len(pairs))
    assert split == prefix["matched"] and (host != "ubuntu" or shared > split)
    a, b = pairs[split]
    change, = prefix["changes"]
    assert a["image_sha256"] == change["jpeg"] and a["key"] == change["proposed"] == "ArrowUp"
    assert b["key"] == change["chosen"] == "ArrowLeft"
    assert a["hud"] == b["hud"] and a["maze_tiles"] == b["maze_tiles"]
    guided = trace["changes"]
    assert guided[0] == dict(change, jpeg=b["image_sha256"])
    picture = {row["frame"]: row for row in rows}
    for event in guided:
        row = picture[event["frame"]]
        assert row["image_sha256"] == event["jpeg"] and row["key"] == event["chosen"]
        assert row["maze_tiles"].index("@") == event["position"]
        assert row["maze_tiles"].index("f") == event["flower"]
        assert row["hud"]["battery"] == event["charge"]
    overrides = [event["frame"] for event in guided if event["proposed"] != event["chosen"]]
    attempt = chase(rows, split)
    entry = next((x for x in attempt["entries"] if x["floor"] == 2), None)
    checks = dict(early_pickup=bool(attempt["pickup"] and attempt["turns"] <= 4),
                  reserve=bool(entry and entry["nutrients"] == 4 and entry["battery"] >= 37),
                  score=card["peak"]["score"] > current["peak"]["score"])
    return dict(game=card, same_initial_moves=split, same_initial_jpegs=shared,
                guided_moves=guided, overridden_frames=overrides,
                attempt=attempt, checks=checks, passed=all(checks.values()))


def compare(selected, mac, ubuntu):
    prefix = replay.read(HERE / "prefix.json")
    original = game("selected", selected)
    rows, current, _ = original
    split = prefix["matched"]
    earlier = next(i for i, row in enumerate(rows) if row["frame"] == 1300)
    prior = chase(rows, earlier)
    baseline = chase(rows, split)
    assert current["peak"]["score"] == 36 and prior["turns"] == baseline["turns"] == 17
    assert prior["entries"][0]["battery"] == baseline["entries"][0]["battery"] == 25
    assert all(rows[earlier + d]["maze_tiles"] == rows[split + d]["maze_tiles"] for d in (-2, 0))
    history = [entry["flowers"] for entry in prior["moves"][:4]]
    assert history == [entry["flowers"] for entry in baseline["moves"][:4]]
    games = {host: game(host, cache) for host, cache in (("mac", mac), ("ubuntu", ubuntu))}
    trials = {host: check(host, original, data, prefix) for host, data in games.items()}
    pairs = list(zip(games["mac"][0], games["ubuntu"][0], strict=True))
    agreement = {key: sum(a.get(key) == b.get(key) for a, b in pairs)
                 for key in ("frame", "tool", "params", "hud", "maze_tiles", "image_sha256")}
    agreed = all(count == len(pairs) for key, count in agreement.items() if key != "image_sha256")
    return dict(selected=dict(game=current, earlier=prior, attempt=baseline), **trials,
                agreement=agreement, passed=agreed and all(trial["passed"] for trial in trials.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("selected", "mac", "ubuntu"):
        cli.add_argument(key, type=Path)
    if not __debug__:
        cli.error("Run with checks enabled")
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
