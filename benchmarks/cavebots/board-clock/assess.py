"""Recalculate the clock and row comparison from the retained measurements."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

from match import CAMERAS, PAIRS, ROLES
from prepare_players import PARENT, HERE, read


def check_rows(event):
    assert event["first"] in ("bands", "packed", "resource")
    assert event["decodes"] == len(event["bands"]) > 0
    count = 0
    for intervals in event["bands"]:
        assert intervals
        end = 0
        for first, last in intervals:
            assert end <= first < last <= 450
            count += last - first
            end = last
    assert event["rows"] == count


def check_trace(folder, pins):
    old, new = [read(folder / f"{role}.json") for role in ROLES]
    assert old["inputs"] == new["inputs"] == pins
    assert old["turns"] == new["turns"] == (2999 if folder.name.startswith("full-") else 449)
    for label in ("crops", "boards", "evidence"):
        assert old[label] and old[label] == new[label], (folder.name, label)
    affected = []
    adjacent = Counter()
    changes = Counter()
    last = 0
    for previous, trial in zip(old["digs"], new["digs"], strict=True):
        check_rows(previous)
        check_rows(trial)
        for key in ("frame", "age", "distance", "board"):
            assert previous[key] == trial[key]
        frame = previous["frame"]
        assert type(frame) is int and last < frame <= 4 * old["turns"] and frame % 4 == 0
        last = frame
        age, distance = previous["age"], previous["distance"]
        expected = previous["first"]
        if distance == 32 and age in (8, 16):
            adjacent[f"checks_{age}"] += 1
            adjacent[f"boards_{age}"] += int(previous["board"])
        if expected == "packed" and distance == 32 and age in (8, 24, 32):
            expected = "bands"
        elif expected == "resource" and distance == 128 and age == 40:
            expected = "packed"
        assert trial["first"] == expected, (folder.name, previous["frame"])
        if previous["first"] == trial["first"]:
            assert previous == trial
        else:
            affected.append(previous["frame"])
            changes["early" if expected == "bands" else "late"] += 1
            changes["reads_saved"] += previous["decodes"] - trial["decodes"]
            changes["rows_saved"] += previous["rows"] - trial["rows"]
    assert affected and sorted(set(affected)) == affected
    assert old["rows"] - new["rows"] == changes["rows_saved"]
    assert old["decodes"] - new["decodes"] == changes["reads_saved"]
    return dict(turns=old["turns"], evidence=old["evidence"], boards=old["boards"], crops=old["crops"],
                affected=affected, adjacent=dict(adjacent), changes=dict(changes),
                rows=[old["rows"], new["rows"]], decodes=[old["decodes"], new["decodes"]])


def timing(folder, frames, pairs):
    with (folder / "clocks.jsonl").open() as f:
        for index, pair in enumerate(pairs):
            order = ROLES if index % 2 == 0 else ROLES[::-1]
            for role in order:
                row = json.loads(next(f))
                ns = row["ns"]
                assert row["role"] == role and row["pair"] == index + 1
                assert len(ns) == 449 and all(type(v) is int and v > 0 for v in ns)
                pair[role]["all"].extend(ns)
                pair[role]["affected"].extend(ns[frame // 4 - 1] for frame in frames)
        assert not f.read().strip()


def clocks(pairs, key):
    times = [[sum(pair[role][key]) for role in ROLES] for pair in pairs]
    savings = [100 * (1 - b / a) for a, b in times]
    return dict(decisions=len(pairs[0]["selected"][key]), pairs_ns=times,
                median_ms=[round(median(series) / 1e6, 4) for series in zip(*times)],
                median_pct_saved=median(savings), faster_pairs=sum(p > 0 for p in savings))


def check_game_pixels(folder, expected):
    """Read each event again from the JPEGs that accompanied the actual commands."""
    from cave_excavation import DigReadback
    from cave_practice import BuildReadback
    from build_read_diagnostic import pictures

    digs, buildings = DigReadback(), BuildReadback()
    names = ("dig_click", "dig_outcome", "cave_build_offer", "cave_build_spend")
    with (folder / "turns.jsonl").open() as log:
        for (obs, (tool, params)), line in zip(pictures(folder), log, strict=True):
            row = json.loads(line)
            packet = dict(vars(obs), grid_frames=row["grid_frames"], fps=row["fps"])
            reply = dict(tool=tool, params=params)
            scene, events = buildings.read_picture(packet, reply)
            assert row["cave_scene"] == scene, obs.frame
            events.update(digs.observe(packet, reply, scene))
            recorded = {key: row[key] for key in names if key in row}
            for item in recorded.values():
                item.pop("image", None)  # Generated proof image filename.
            assert json.loads(json.dumps(events)) == recorded, obs.frame
    assert digs.summary() == expected["digs"]


def verify(root):
    source = root / "evidence"
    host = read(source / "host.json")
    assert host["selected"] == read(PARENT / "package.json")["notebook"]
    assert host["trial"] == read(HERE / "package.json")["notebook"]
    pair_runs = [{role: dict(all=[], affected=[]) for role in ROLES} for _ in range(PAIRS)]
    games = {}
    adjacent = Counter()
    for case, pins in CAMERAS.items():
        folder = source / case
        game = check_trace(folder, pins)
        games[case] = game
        adjacent.update(game["adjacent"])
        if game["turns"] == 449:
            timing(folder, game["affected"], pair_runs)
    totals = {key: [sum(g[key][i] for g in games.values()) for i in range(2)] for key in ("rows", "decodes")}
    totals.update({key: sum(g[key] for g in games.values()) for key in ("turns", "boards", "crops")})
    totals["affected"] = sum(len(g["affected"]) for g in games.values())
    focused, overall = (clocks(pair_runs, k) for k in ("affected", "all"))
    assert totals["turns"] == 7345 and overall["decisions"] == 1347
    rank = (95 * overall["decisions"] + 99) // 100
    overall["median_p95_ms"] = [round(median(sorted(p[role]["all"])[rank - 1] for p in pair_runs) / 1e6, 4)
                                for role in ROLES]
    live = read(root / "live/summary.json")
    assert live["practice_date"] == "2035-12-16" and live["practice_seed_salt"] == "cave-board-clock-v1"
    assert live["selected"]["seed"] == live["trial"]["seed"]
    for role in ROLES:
        data = live[role]
        assert data["notebook"] == host[role]
        assert data["game_s"] == 30 and data["moves"] == 149 and data["confirmed_previous_actions"] == 148
        assert data["frames"] == 596 and data["input_timeouts"] == 0
    assert live["passed"] and live["matching_pictures"] == 596 and live["matching_moves"] == 149
    assert live["same_pictured_outcome"]
    for key in ("ordered_jpegs_sha256", "battle_start", "battle_end", "battle_seconds", "digs",
                "excavated_click_frames", "paid_buildings"):
        assert live["selected"][key] == live["trial"][key]
    assert live["trial"]["battle_seconds"] == (live["trial"]["battle_end"] - live["trial"]["battle_start"]) / 20
    passed = (focused["median_pct_saved"] >= 10 and overall["median_pct_saved"] >= -2
              and totals["rows"][1] < totals["rows"][0])
    return dict(**host, totals=totals, adjacent=dict(adjacent), games=games, affected=focused,
                overall=overall, live=live, passed=passed)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--check", type=Path)
    parser.add_argument("--live", type=Path, nargs=2, metavar=("KIT", "SOURCE"),
                        help="Rebuild the practice result from the original cameras and receipts")
    if not __debug__:
        parser.error("Enable assertions for evidence verification")
    args = parser.parse_args()
    result = verify(args.root)
    if args.live:
        from live_pair import compare
        from reader import VOTES

        sys.path.insert(0, str(VOTES))
        kit, source = (path.resolve() for path in args.live)
        assert compare(args.root / "live", kit, source) == result["live"]
        for role, folder in zip(ROLES, ("live-parent", "live-trial"), strict=True):
            check_game_pixels(args.root / "live" / folder, result["live"][role])
    if args.check:
        assert read(args.check) == result
        print("Verified", result["system"], result["totals"], result["passed"])
    else:
        print(json.dumps(result, indent=2, allow_nan=False))
