"""Decide whether the photographed restart and the surrounding practice results are reproducible."""
from native import HERE, load


def qualify():
    package = load(HERE / "package.json")
    linux = load(HERE / "ubuntu-results.json")
    mac = load(HERE / "mac-results.json")
    starts = load(HERE / "starts.json")
    for path in ("installed-tests.txt", "ubuntu-tests.txt"):
        log = (HERE / path).read_text()
        if f"Ran {package['installed_tests']} tests" not in log or not log.rstrip().endswith("OK"):
            raise ValueError("Installed tests are incomplete")
    for game, count in (("june18",149),("july2",299),("july14",299)):
        p, c = linux[game]["parent"], linux[game]["revised"]
        if not all(row["decisions"] == count and row["frames"] == 4*count
                   and not any(row["failures"].values()) for row in (p,c)):
            raise ValueError(f"Incomplete game in {game}")
        if c["notebook"] != package["notebook"] or c["first_life"] != p["first_life"] or c["best"] < p["best"]:
            raise ValueError(f"First flight or high score regressed in {game}")
        if starts[game]["matched_live_decisions"] != count or starts[game]["photographed_titles_without_a_start"]:
            raise ValueError(f"Unexplained title decision in {game}")
    case = linux["june18"]
    p,c = case["parent"],case["revised"]
    split = case["first_different_action"]
    if (case["original_parent_match"] != {"pictures":596,"actions":149}
            or not split["earlier_cameras_match"] or split["decision"] != 528 or split["first_changed_picture"] != 533
            or p["first_life"] != 8 or p["titles"][1]["frames"] != 72 or len(p["lives"]) != 1
            or c["titles"][1]["accepted_starts"] != [{"frame":528,"run_frame":529}]
            or len(c["lives"]) != 2 or c["lives"][1]["start"] != 533
            or c["lives"][1]["pictured_counter_frames"] < 50):
        raise ValueError("The camera did not establish another life")
    if mac["matching_pictures"] != 596 or mac["first_different_action"] is not None:
        raise ValueError("Unexplained change on Mac")
    old = load(HERE / "regressions.json")
    if (len(old["flight"]) != 14 or any(v["status"] != "matched" for v in old["flight"].values())
            or sum(v["matching_controls"] for v in old["flight"].values()) != 2386
            or len(old["mixed"]["games"]) != 8
            or sum(v["matching_actions"] for v in old["mixed"]["games"].values()) != 1192):
        raise ValueError("An earlier practice circuit changed")
    replay = load(HERE / "replays.json")
    if (len(replay) != 6 or any(v["requests"] != 149 for v in replay.values())
            or [(n,c["frame"]) for n,v in replay.items() for c in v["changes"]] != [("june18",528)]):
        raise ValueError("An earlier painted-flight decision changed unexpectedly")
    host, stock = load(HERE / "kaggle/hosted.json"),load(HERE / "kaggle/starters.json")
    if ((host["status"],host["is_private"],host["enable_internet"]) != ("COMPLETE",True,False)
            or host["release_notebook"] != package["notebook"] or host["returned_sha256"] != stock["downloaded"]
            or host["compiled_helpers_in_output"] != package["native_helpers"] or len(stock["games"]) != 4
            or any(not v["qualifies"] or v["matching_pictures"] != 149 or v["matching_controls"] != 149
                   or v["receipts_due"] != 148 for v in stock["games"].values())):
        raise ValueError("Kaggle download or starter comparison failed")
    return {"qualified":True,"notebook":package["notebook"],"linux_decisions":1494,"linux_pictures":5976,
            "mac_decisions":298,"mac_pictures":1192,"recovered_pictures":p["titles"][1]["frames"]-c["titles"][1]["frames"],
            "second_life_gates":c["lives"][1]["peak"],"fresh_high_scores":{n:linux[n]["revised"]["best"] for n in ("july2","july14")},
            "kaggle_starter_pictures_and_controls":596,"previous_flight_and_mixed_controls":3578}


if __name__ == "__main__":
    import json
    print(json.dumps(qualify(),indent=2))
