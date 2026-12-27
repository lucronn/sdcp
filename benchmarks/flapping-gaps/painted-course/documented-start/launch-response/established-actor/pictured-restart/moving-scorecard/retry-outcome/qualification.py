"""Summarize the restored camera measurements and check release evidence."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_text())


def paired_games():
    courses = {}
    decisions = pictures = 0
    package = load("package.json")
    parent = load("../package.json")
    for name, pair in load("ubuntu-results.json").items():
        expected = 299 if name.startswith("july") else 224
        for side, notebook in (("parent", parent), ("revised", package)):
            run = pair[side]
            assert run["notebook"] == notebook["notebook"]
            assert run["decisions"] == expected and run["frames"] == 4 * expected
            assert not any(run["failures"].values())
            decisions += run["decisions"]
            pictures += run["frames"]
        assert pair["recognition"]["matched_live_decisions"] == expected
        assert pair["first_different_action"] is None
        assert pair["matching_pictures"] == 4 * expected
        if name.startswith("july"):
            assert pair["original_parent_match"] == {"pictures": 1196, "actions": 299}
        scores = {side: [life["peak"] for life in pair[side]["lives"]]
                  for side in ("parent", "revised")}
        courses[name] = scores
    assert set(courses) == {"july2", "july14", "sept4", "sept17"}
    assert (decisions, pictures) == (2092, 8368)
    return courses, decisions, pictures


def supporting_evidence():
    retry = load("second-press.json")
    assert retry["previous_lives"] == [0, 5] and retry["revised_lives"] == [0, 5, 0]
    assert retry["previous_press"] == 460 and retry["previous_receipt"]["received_frame"] == 461
    assert retry["first_different_action"]["decision"] == 480
    assert retry["additional_receipt"]["received_frame"] == 481
    assert (retry["first_later_title"], retry["first_later_counter"]) == (485, 493)
    assert load("mac-results.json")["july14"]["parent"]["best"] == 0
    assert load("mac-results.json")["july14"]["revised"]["best"] == 5
    for name in ("installed-tests.txt", "ubuntu-tests.txt"):
        log = (HERE / name).read_text()
        assert "Ran 984 tests" in log and log.rstrip().endswith("OK")
    history = load("regressions.json")
    flight = sum(row["matching_controls"] for row in history["flight"].values())
    mixed = sum(row["matching_actions"] for row in history["mixed"]["games"].values())
    assert (flight, mixed) == (2386, 1192)
    august = load("august-replays.json")
    assert set(august) == {"aug3", "aug15"}
    assert all(row["matching_actions"] == row["requests"] == 224 for row in august.values())
    games = load("kaggle/starters.json")["games"]
    assert len(games) == 4 and all(row["qualifies"] and row["receipts_due"] == 148
                                  and row["matching_pictures"] == row["matching_controls"] == 149
                                  for row in games.values())
    hosted = load("kaggle/hosted.json")
    assert hosted["status"] == "COMPLETE" and hosted["is_private"]
    assert hosted["release_notebook"] == load("package.json")["notebook"]
    assert hosted["source_cells"] == 28 and len(hosted["compiled_helpers_in_output"]) == 7
    return {"older_flight_controls": flight, "mixed_controls": mixed, "starter_controls": 596,
            "august_recorded_controls": 448, "installed_tests_each_platform": 984}


if __name__ == "__main__":
    courses, decisions, pictures = paired_games()
    print(json.dumps({"ubuntu_lives": courses, "decisions": decisions, "pictures": pictures,
                      "mac_best": [0, 5], **supporting_evidence()}, indent=2))
