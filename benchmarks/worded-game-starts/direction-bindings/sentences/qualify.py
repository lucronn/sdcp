"""Apply the published selection criteria to the recorded observations."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def qualification():
    game = read("ubuntu.json")
    counts = read("same-picture.json")
    stock = read("ubuntu-stock.json")
    history = read("compatibility.json")
    hosted = read("hosted.json")
    package = read("package.json")
    archives = read("archives.json")
    release = read("release.json")
    bindings = counts["sentences"]
    positive = [value for name, value in bindings.items() if not name.startswith("invalid")]
    invalid = [value for name, value in bindings.items() if name.startswith("invalid")]
    legacy = [value for name, value in counts["previous"].items() if not name.startswith("invalid")]
    actions = game["same_pictured_direction"]
    stock_games = stock["games"].values()
    all_raw = {"ubuntu-boundaries.tar.gz", "ubuntu-stock.tar.gz", "camera-readings.tar.gz",
               "previous-briefs.tar.gz", "legend-briefs.tar.gz", "sentences-briefs.tar.gz"}
    all_raw.update(name + ".tar.gz" for name in game["games"])
    checks = {
        "named_directions_on_one_picture": sum(v["matched"] for v in positive) == sum(v["total"] for v in positive) == 216,
        "wait_on_all_ambiguous_or_unrelated": sum(v["matched"] for v in invalid) == sum(v["total"] for v in invalid) == 8,
        "improves_over_prior_download": sum(v["matched"] for v in legacy) < 216,
        "new_live_games": game["passed_new_game_requirements"],
        "same_opening_different_key": actions["pairs"][0]["left_picture"] == actions["pairs"][0]["right_picture"]
            and actions["pairs"][0]["left_key"] != actions["pairs"][0]["right_key"]
            and actions["pairs"][0]["left_direction"] == actions["pairs"][0]["right_direction"] == "right",
        "ordinary_arrow_game_played": game["ordinary_arrows"]["comparable"] > 0,
        "four_stock_games_keep_all_original_controls_and_pictures": stock["passed"] and len(stock_games) == 4 and all(
            game["qualifies"] and game["matching_controls"] == game["matching_pictures"] == game["trial"]["turns"]
            == game["installed"]["turns"] == 149 for game in stock_games),
        "offline_save_layouts": sorted(stock["save_layouts"]) == ["flat", "nested"],
        "reproduce_every_old_decision_in_both_episode_orders": all(history["paired"][order]["different"] == 0
            and len(history["paired"][order]["episodes"]) == 32 and history["paired"][order]["same"] == 6418
            for order in ("forward", "reverse")),
        "kaggle_returned_frozen_offline_cpu_notebook": hosted["version"] == 1 and hosted["status"] == "COMPLETE"
            and hosted["release_notebook"] == package["notebook"] == release["notebook"] and hosted["is_private"]
            and not any(hosted[key] for key in ("enable_internet", "enable_gpu", "enable_tpu"))
            and hosted["competition_sources"] == ["generalist-gaming-agent"] and hosted["source_cells"] == 27
            and sorted(hosted["compiled_helpers_in_output"]) == sorted(package["native_helpers"])
            and len(package["native_helpers"]) == 6 and hosted["output"]["rows"] == [{"game_id":"placeholder","score":0.0}],
        "package_tests": package["installed_tests"] == 882 and "Ran 882 tests" in (HERE/"installed-tests.txt").read_text()
            and (HERE/"installed-tests.txt").read_text().rstrip().endswith("OK"),
        "public_source_notebook_and_original_measurements": all_raw <= archives.keys()
            and archives["sdcp-contest.ipynb"]["sha256"] == release["notebook"]
            and archives["practice-source.tar.gz"]["sha256"] == release["source"],
    }
    return {"release": release["release"], "notebook": release["notebook"], "passed": all(checks.values()), "checks": checks}


if __name__ == "__main__":
    outcome = qualification()
    (HERE / "qualification.json").write_text(json.dumps(outcome, indent=2) + "\n")
    print(json.dumps(outcome, indent=2))
    raise SystemExit(0 if outcome["passed"] else 1)
