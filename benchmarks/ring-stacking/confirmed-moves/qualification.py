"""Check the published practice scorecards against the registered four-ring trial."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def clean(card):
    return (card["complete_schedule"] and card["completed"] and card["minimum_met"]
            and (card["decisions"], card["receipts"]) == (299, 298)
            and card["game_drops"] == 15 and card["space_presses"] == card["credited_lifts_and_drops"] == 30
            and len(card["transfers"]) == 15 and all(t["legal_and_delivered"] for t in card["transfers"])
            and not card["same_peg_returns"] and not card["unverified"] and card["delivered_controls_allowed"]
            and len(card["clicks"]) == 1 and card["clicks"][0]["pictured_plus"] and card["final_photo"])


def qualify():
    trial = read("package.json")
    original = read("../package.json")
    result = {"candidate":trial["notebook"], "parent":original["notebook"], "hosts":{}}
    for host in ("mac","ubuntu"):
        earlier = read(f"../{host}-results.json")["trial-four"]
        games = read(f"{host}-results.json")
        pairs = {"original_board":(earlier,games["revised-four"]), "square_board":(games["original-square"],games["revised-square"])}
        host_results = {}
        for name,(a,b) in pairs.items():
            if a["seed"] != b["seed"] or a["notebook"] != original["notebook"] or b["notebook"] != trial["notebook"]:
                raise ValueError(f"{host} {name} has a different seed or notebook")
            assert a["complete_schedule"] and a["decisions"] == 299 and a["receipts"] == 298
            host_results[name] = {"old_finished":a["completed"],"old_drops":a["game_drops"],"old_seconds":a["first_final_s"],
                                  "new_finished":b["completed"],"new_drops":b["game_drops"],"new_seconds":b["first_final_s"],
                                  "clean_solution":bool(clean(b))}
        result["hosts"][host] = host_results
    stock = read("public-starters.json")
    assert stock["driver"] == trial["notebook"] and stock["comparison"] == original["notebook"]
    assert stock["status"] == "matched_observations" and stock["first_stop"] is None
    receipts = sum(g["receipts"] for g in stock["games"].values())
    assert len(stock["games"]) == 4 and stock["matched"] == 596 and receipts == 592
    result["starter_controls"] = stock["matched"]
    result["starter_receipts"] = receipts
    replays = [read(name) for name in ("wide-replay.json","narrow-replay.json","kaggle/returned-four.json","kaggle/returned-square.json")]
    hosted = read("kaggle/hosted.json")
    assert hosted["release_notebook"] == trial["notebook"] and hosted["is_private"] and hosted["status"] == "COMPLETE"
    assert not hosted["enable_internet"] and hosted["competition_sources"] == ["generalist-gaming-agent"]
    assert hosted["compiled_helpers_in_output"] == trial["native_helpers"] and len(trial["native_helpers"]) == 7
    for i,(entry,count) in enumerate(zip(replays,(149,149,299,299),strict=True)):
        assert entry["status"] == "matched" and entry["matching_controls"] == entry["verified_requests"] == count
        assert entry["notebook"] == (trial["notebook"] if i<2 else hosted["returned_sha256"])
    result["three_ring_controls_replayed"] = sum(c["matching_controls"] for c in replays[:2])
    result["kaggle_returned_controls_replayed"] = sum(c["matching_controls"] for c in replays[2:])
    result["passed_registered_boards_on_both_hosts"] = all(v["clean_solution"] for host in result["hosts"].values() for v in host.values())
    return result


if __name__ == "__main__":
    print(json.dumps(qualify(),indent=2))
