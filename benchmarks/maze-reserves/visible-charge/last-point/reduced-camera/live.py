"""Check both fresh organizer games against their own original cameras and receipts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from outcomes import clean_receipt, frames, ledger, read


def inspect(root, role, pin):
    folder = root / "games" / role
    audit = read(root / "records" / role / "audit.json")
    practice = read(folder / "practice.json")
    native, = read(folder / "gga_run_details.json")["per_game_results"]
    rows = ledger(folder)
    if audit["notebook"] != pin["notebook"] or practice["notebook_sha256"] != pin["notebook"]:
        raise ValueError(f"Unregistered {role} notebook")
    if audit["agent"] != pin["agent"] or practice["source_sha256"] != pin["agent"]:
        raise ValueError(f"Unexpected installed {role} participant")
    acks = [clean_receipt(right, left) for left, right in zip(rows, rows[1:])]
    cadence = native["cadence_stats"]
    latency = [r["relay_ms"] for r in rows]
    clean = (audit["clock_complete"] and audit["clean_inputs"] and native["status"] == "ok"
             and audit["pictured_date"] == "2035-11-18" and audit["game_s"] == 200
             and audit["delivered"] == audit["matched_actions"] == len(rows) == 999
             and [r["frame"] for r in rows] == list(range(4, 4000, 4))
             and native["picture_stats"]["drawn"] == 4000 and all(acks)
             and not any(cadence[k] for k in ("refused", "dropped", "replaced", "relaunches", "reloads")))
    result = dict(clean=clean, notebook=pin["notebook"], seed=audit["seed"], decisions=len(rows),
                  verified_receipts=sum(acks), peak=audit["pictured_peak"], seconds=audit["game_s"],
                  rendering=practice["rendering"], errors=native["action_errors"],
                  relay_median_ms=statistics.median(latency),
                  relay_p95_ms=statistics.quantiles(latency,n=100,method="inclusive")[94],
                  gateway=audit["gateway_row"], cadence=cadence)
    return result, frames(folder / "decisions.zst", rows)


def compare(root):
    left, originals = inspect(root, "parent", read(HERE.parent / "package.json"))
    right, trials = inspect(root, "trial", read(HERE / "package.json"))
    counts = dict.fromkeys(("jpeg", "tool_and_parameters", "hud", "maze_tiles"), 0)
    first = {}
    timing = Counter()
    for (a, original), (b, trial) in zip(originals, trials, strict=True):
        if a["frame"] != b["frame"]:
            raise ValueError("Different observation clocks")
        pairs = dict(jpeg=(original, trial), tool_and_parameters=([a["tool"],a["params"]], [b["tool"],b["params"]]),
                     hud=(a.get("hud"), b.get("hud")), maze_tiles=(a.get("maze_tiles"),b.get("maze_tiles")))
        for name, (x, y) in pairs.items():
            if x == y:
                counts[name] += 1
            elif name not in first:
                first[name] = dict(frame=a["frame"], seconds=a["seconds"],
                                   original=a["image_sha256"] if name=="jpeg" else x,
                                   trial=b["image_sha256"] if name=="jpeg" else y)
        prev, now = a["previous"], b["previous"]
        if prev and now:
            timing[now["received_frame"] - prev["received_frame"], now["run_frame"] - prev["run_frame"]] += 1
    passed = (left["clean"] and right["clean"] and left["seed"] == right["seed"]
              and left["peak"] == right["peak"] and all(v == 999 for v in counts.values()))
    return dict(parent=left, trial=right, matches=counts, first_differences=first,
                receipt_deltas=[dict(received=r, executed=e, count=n) for (r,e),n in sorted(timing.items())],
                passed=passed)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    result = compare(args.root.resolve())
    (args.root/"evidence/live.json").write_text(json.dumps(result, indent=2)+"\n")
    print(result["passed"], result["matches"], result["first_differences"])
