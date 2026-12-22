"""Score the two original games using the organizer receipts and observed cell changes."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
FLAGS = HERE.parent
sys.path.insert(0, str(FLAGS / "dotted-hint-zero"))
from check_hint import scan
from outcomes import references
from results import score_actions, study_headings
from referee import read


def compare(captures, case, study=HERE):
    game = scan(captures, case, study)
    for role, row in game["players"].items():
        folder = captures / case / role
        camera = read(folder, extra_headings=[*study_headings(), *references(study)])
        _, moves, _ = score_actions(folder, {"last_scored_frame": camera["scored_at_frame"], "headings": camera["headings"]})
        reveals = {c["frame"] for c in camera["clicks"] if c["acknowledged"] and c.get("after") == "open"}
        if case == "f":
            row["first_reveal_past_73"] = next(
                (m for m in moves if m["open_before"] >= 73 and m["frame"] in reveals
                 and (m["response"] or {}).get("newly_opened")), None
            )
        marks = [m for m in moves if m["square"] is not None
                 and (m["response"] or {}).get("new_flags") == [m["square"]]]
        row["board_marks"] = len(marks)
        row["first_board_mark_after_80"] = next((m for m in marks if m["open_before"] == 80), None)
        with tarfile.open(folder / "game.tar.gz") as archive:
            original, = json.load(archive.extractfile("gga_run_details.json"))["per_game_results"]
        cadence = original["cadence_stats"]
        row["clean"] = (row["seconds"] == 60 and row["decisions"] == cadence["replies"] == 299
                        and not row["missing"] and row["drawn"] == 1200 and not original.get("wall_capped_s")
                        and all(cadence[k] == 0 for k in ("refused", "dropped", "reloads", "relaunches"))
                        and row["action_errors"] == original["render_stats"]["input_timeouts"] == original["dropped"] == 0
                        and row["all_clicks_acknowledged"] and row["unknown_pictures"] == 0
                        and "unrecognized" not in row["headings"])
        row["won"] = "win" in row["headings"] and (row["safe"], row["flags"]) == (80, 20)
    old, trial = game["players"]["release"], game["players"]["trial"]
    assert (old["host"], old["arch"]) == (trial["host"], trial["arch"])
    no_regression = (trial["safe"] >= old["safe"] and (not old["won"] or trial["won"])
                     and ("loss" not in trial["headings"] or "loss" in old["headings"]))
    game["passed"] = (old["clean"] and trial["clean"] and no_regression
                      and (case != "f" or trial["first_reveal_past_73"] is not None and trial["safe"] > 73))
    return game


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path)
    parser.add_argument("case")
    parser.add_argument("--study", type=Path, default=HERE)
    args = parser.parse_args()
    print(json.dumps(compare(args.captures, args.case, args.study), indent=2))
