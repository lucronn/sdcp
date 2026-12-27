"""Reconcile independent short games between platforms and report the separate long-map test."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def turns(folder):
    return [json.loads(line) for line in (folder / "turns.jsonl").read_text().splitlines()]


def compare_turns(a, b):
    left, right = turns(a), turns(b)
    counts = Counter()
    for first, second in zip(left, right, strict=True):
        assert first["frame"] == second["frame"]
        counts["same_decision_pictures"] += first["image_sha256"] == second["image_sha256"]
        counts["same_controls"] += (first["tool"], first["params"]) == (second["tool"], second["params"])
    return {"decisions": len(left), **counts}


def first_delivery_difference(root, case):
    left, right = (turns(root / case / role) for role in ("selected", "trial"))
    for i, (a, b) in enumerate(zip(left, right, strict=True)):
        assert a["frame"] == b["frame"]
        if i == 0:
            continue
        previous = left[i-1], right[i-1]
        if (previous[0]["tool"], previous[0]["params"]) != (previous[1]["tool"], previous[1]["params"]):
            break
        deliveries = [row["previous"]["run_frame"] for row in (a, b)]
        if deliveries[0] != deliveries[1]:
            return {"order_frame": previous[0]["frame"], "tool": previous[0]["tool"],
                    "delivery_frames": deliveries, "next_decision": a["frame"]}
    return None


def compare(mac_dir, ubuntu_dir, historical_dir, mac, ubuntu, fresh_dir, fresh_card, host):
    between_hosts = {}
    for case in ("april", "july", "august"):
        sides = {}
        for role in ("parent", "trial"):
            folder = "selected" if role == "parent" and case != "april" else role
            a, b = mac["cases"][case][role], ubuntu["cases"][case][role]
            assert a["notebook"] == b["notebook"] and a["seed"] == b["seed"]
            sides[role] = compare_turns(mac_dir / case / folder, ubuntu_dir / case / folder)
            sides[role]["same_outcomes"] = all(a[k] == b[k] for k in (
                "paid", "excavated", "battle_s", "unconfirmed_q", "official", "raw"))
        between_hosts[case] = sides

    old = read(historical_dir / "practice.json")
    current = mac["cases"]["full-august"]
    assert (old["seed"], old["practice_date"], old["practice_seed_salt"]) == (
        current["parent"]["seed"], current["date"], current["salt"])
    archival_match = compare_turns(historical_dir, mac_dir / "full-august/selected")
    archival_match["previous_notebook"] = old["notebook_sha256"]
    archival_match["current_selected"] = current["parent"]["notebook"]

    result = {"short_gate_mac": mac["qualification"], "short_gate_ubuntu": ubuntu["qualification"],
              "cross_platform_short_games": between_hosts, "historical_august_baseline": archival_match}
    if fresh_card is None:
        result["independent_ten_minute_map"] = {"host":host, "complete_pair":False, "deltas":None,
                                               "improved_on_this_map":None}
        return result
    fresh = fresh_card["cases"]["full-september"]
    a, b = fresh["parent"], fresh["trial"]
    deltas = {k: b[k] - a[k] for k in ("paid", "excavated", "battle_s", "unconfirmed_q")}
    improved = (deltas["paid"] >= 0 and deltas["excavated"] >= 0 and
                (deltas["paid"] > 0 or deltas["excavated"] > 0) and
                deltas["battle_s"] >= -.2 and deltas["unconfirmed_q"] <= 0)
    result["independent_ten_minute_map"] = {
        "host":host, "complete_pair":True, "deltas": deltas, "improved_on_this_map": improved,
        "first_changed_picture": fresh["first_changed_picture"],
        "first_changed_move": fresh["first_changed_move"],
        "first_prior_delivery_difference": first_delivery_difference(fresh_dir, "full-september"),
    }
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("mac_dir","ubuntu_dir","historical_dir","mac_card","ubuntu_card"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--fresh-dir",type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fresh-card",type=Path)
    mode.add_argument("--incomplete-schedule",type=Path,help="Clock audit for an unfinished pair")
    parser.add_argument("--fresh-host",choices=("Mac","Ubuntu"),default="Mac")
    args = parser.parse_args()
    if args.incomplete_schedule:
        audit = read(args.incomplete_schedule)
        assert audit.get("complete_pair") is False or any(
            isinstance(r,dict) and r.get("complete_schedule") is False for r in audit.values())
        fresh = None
    else:
        fresh = read(args.fresh_card or args.mac_card)
    print(json.dumps(compare(args.mac_dir,args.ubuntu_dir,args.historical_dir,read(args.mac_card),
                             read(args.ubuntu_card),args.fresh_dir or args.mac_dir,
                             fresh,args.fresh_host),indent=2))
