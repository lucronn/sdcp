"""Compare packets sent over the relay, actual controls, and original organizer outputs."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "crate-pushing/goal-check"))
from roster import GAMES, compare_circuits, read, read_circuit, retain_circuit

LABELS = {"title", "genre", "game_id"}
DATES = {"mac": "2026-07-23", "linux": "2027-01-19"}
FRESH_SALT = "withheld-january-19"
FRAMES = list(range(4, 600, 4))


def read_arm(folder, arm, host, identity, raw):
    actual = read_circuit(folder, identity, raw=raw, practice_date=DATES[host])
    practice = read(folder / "practice.json")
    organizer = read(folder / "gga_run_details.json")["per_game_results"]
    if raw:
        packets = read(folder / "packets.json")
    else:
        packets = json.loads(gzip.decompress((folder / "packets.json.gz").read_bytes()))
    assert list(packets) == GAMES
    for receipt in [practice, *practice["episodes"]]:
        assert receipt.get("practice_game_labels") == ("withheld" if arm == "withheld" else None)
        assert receipt.get("practice_seed_salt") == (FRESH_SALT if host == "linux" else None)
        assert receipt.get("practice_request_builder") == ("reuse-tool-catalog" if host == "linux" else None)
    for game, rec in zip(GAMES, organizer, strict=True):
        turns, stats = actual[game]
        rows = packets[game]
        assert len(rows) == len(turns) and len(rows) > 0
        ids = set()
        for row in rows:
            frame = row["frame"]
            assert row["image"] == turns[frame]["image_sha256"] and "info" in row["fields"]
            assert row["strip"] and row["strip"][-1][1] == row["image"]
            info = row["info"]
            assert info.get("description") and info.get("controls")
            assert LABELS.intersection(info) == (LABELS if arm == "named" else set())
            if arm == "named":
                assert info["game_id"] == game and info["genre"] and info["title"]
            ids.add(row["tools"])
        assert len(ids) == 1
        stats.update(drawn=rec["picture_stats"]["drawn"], input_timeouts=rec["render_stats"]["input_timeouts"],
                     hangs=rec["render_stats"]["hangs"])
    return actual, packets


def compare(root, host, *, raw=False):
    identity = read(HERE / "inputs.json")["notebook"]
    named, public = read_arm(root / "named", "named", host, identity, raw)
    withheld, masked = read_arm(root / "withheld", "withheld", host, identity, raw)
    games = compare_circuits(named, withheld)
    for game, result in games.items():
        a, b = named[game][0], withheld[game][0]
        x, y = {r["frame"]: r for r in public[game]}, {r["frame"]: r for r in masked[game]}
        common = sorted(x.keys() & y.keys())
        assert named[game][1]["seed"] == withheld[game][1]["seed"]
        strip_matches = 0
        first = {}
        for f in sorted(x.keys() | y.keys()):
            if f not in common:
                first.setdefault("missing_turn", f)
                continue
            info = {k: v for k, v in x[f]["info"].items() if k not in LABELS}
            if (info, x[f]["tools"], x[f]["fields"]) != (y[f]["info"], y[f]["tools"], y[f]["fields"]):
                first.setdefault("brief_tools_or_fields", f)
            if x[f]["strip"] == y[f]["strip"]:
                strip_matches += 1
            else:
                first.setdefault("recent_pictures", f)
            if x[f]["image"] != y[f]["image"]:
                first.setdefault("decision_picture", f)
            if (a[f]["tool"], a[f]["params"]) != (b[f]["tool"], b[f]["params"]):
                first.setdefault("control", dict(frame=f, seconds=f / 20,
                    same_picture=x[f]["image"] == y[f]["image"], named=[a[f]["tool"], a[f]["params"]],
                    withheld=[b[f]["tool"], b[f]["params"]]))
        result["named"] = result.pop("installed")
        result["withheld"] = result.pop("trial")
        result.update(first_difference=first, matching_recent_strips=strip_matches,
                      named_labels_present=len(x), withheld_labels_absent=len(y))
        result["qualifies"] = (result["qualifies"] and not first and common == FRAMES and
                               all(side["drawn"] == 600 and not side["input_timeouts"] and not side["hangs"]
                                   for side in (result["named"], result["withheld"])))
    return games


def retain(root, target):
    identity = read(HERE / "inputs.json")["notebook"]
    for arm in ("named", "withheld"):
        retain_circuit(root / arm, target / arm, identity)
        packets = (root / arm / "packets.json").read_bytes()
        (target / arm / "packets.json.gz").write_bytes(gzip.compress(packets, mtime=0))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("host", choices=DATES)
    cli.add_argument("--raw", action="store_true")
    cli.add_argument("--retain", type=Path)
    args = cli.parse_args()
    report = compare(args.root, args.host, raw=args.raw)
    if args.retain:
        retain(args.root, args.retain)
        assert report == compare(args.retain, args.host)
    print(json.dumps(report, indent=2))
