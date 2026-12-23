"""Replay the following decisions against the route visible on the original picture."""

import json
import sys
from argparse import ArgumentParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "first-contact-on-restart"))
from clearance import decision
from measure import KEYS, parsed, read
from score import keys_at


def measure(root, kit):
    sys.path[:0] = [str(root / "pins/selected-held6/player"), str(kit)]
    import agent

    results = read(HERE / "results.json")
    targets = read(HERE.parent / "hold-the-racing-escape/next-turns.json")
    out = {}
    for road, record in targets.items():
        if not results["roads"][road]["eligible"]:
            continue
        road_rows = {}
        original = record["decision"]
        f = original["frame"]
        intended = [KEYS[i] for i in original["routes"]["free_after_queue"]["path"]]
        for role in ("selected", "turn"):
            use = results["selected"][role + "-" + road]
            race = root / use / (road + "-player")
            packets = {p["frame"]: p for p in parsed(race, "packets.jsonl")}
            rows = [decision(race, packets, agent, at) for at in range(f, f + 20, 4)]
            # The last response acts after the original one-second horizon.
            actual = original["queue"] + [
                k for at in range(f, f + 16, 4) for k in keys_at(race, at)
            ]
            assert len(actual) == len(intended) == 20
            assert (
                rows[0]["routes"]["free_after_queue"]
                == original["routes"]["free_after_queue"]
            )
            if role == "turn":
                assert actual[:8] == intended[:8]
            mismatch = next(
                (
                    t
                    for t, (a, b) in enumerate(zip(intended, actual, strict=True), 1)
                    if a != b
                ),
                None,
            )
            road_rows[role] = {
                "decisions": rows,
                "accepted_keys": actual,
                "first_tick_off_original_route": mismatch,
            }
        out[road] = road_rows
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("recordings", type=Path)
    p.add_argument("kit", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = measure(a.recordings.resolve(), a.kit.resolve())
    dest = HERE / "next-cameras.json"
    if a.check:
        assert data == read(dest)
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print(
        {
            r: {k: v["first_tick_off_original_route"] for k, v in m.items()}
            for r, m in data.items()
        }
    )
