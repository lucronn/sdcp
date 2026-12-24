"""Check both game clocks, observed maze layouts and points on consecutive original pictures."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "two-flowers"))
from check import compare, first_settled_walls, read, rows_by_frame, shared_score


def audit(stages, games, board, *, builds=HERE / "builds.json", schedule_file=HERE / "schedule.json", picture_scores=None):
    identities = read(builds)
    schedule = read(schedule_file)
    expected = schedule["boards"][board]
    for role, folder in (("release", "released"), ("trial", "trial")):
        path = stages / folder / "sdcp-contest.ipynb"
        assert sha256(path.read_bytes()).hexdigest() == identities[role]["notebook"]
    sys.path[:0] = [str(stages / "released/source"), str(stages / "released/kit")]
    old, new = [games / (board + "-" + role) for role in ("released", "trial")]
    result = compare(
        stages / "released",
        stages / "trial",
        old,
        new,
        schedule["seconds"],
        identities=identities,
        picture_scores=picture_scores,
    )
    walls = {}
    end = {}
    for role, folder in (("release", old), ("trial", new)):
        practice = read(folder / "practice.json")
        requested_date = expected.get("requested_date", expected["date"])
        if "practice_date" in practice:
            assert practice["practice_date"] == requested_date
        else:
            # Older organizers had no date argument. Check their retained opening and pinned default seed.
            opening = practice.get("opening_layout") or {}
            if (requested_date is not None or expected.get("seed") is None or practice["seed"] != expected["seed"]
                    or opening.get("pictured_date") != expected["date"]):
                raise ValueError("A legacy recording does not establish the registered default board")
        turns = rows_by_frame(folder)
        walls[role] = first_settled_walls(folder, turns)
        last = max(turns)
        end[role] = {
            "last_decision_frame": last,
            "last_decision_pair": shared_score(folder, turns, last),
        }
        # Also retain the last delivered game pictures, even when the number on the final decision changed.
        from camera import read_panel, score_panel

        retained = read(folder / "last-pair.json")
        final = []
        for seconds, key in retained:
            raw = (folder / "decision-pictures" / (key + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == key
            final.append(
                {
                    "frame": round(seconds * 20),
                    "picture": key,
                    "hud": read_panel(score_panel(raw)),
                }
            )
        if len(final) != 2 or final[0]["frame"] + 1 != final[1]["frame"]:
            raise ValueError("The organizer's final two delivered pictures are missing")
        end[role]["last_two_delivered_frames"] = final
        if walls[role] and walls[role]["date"] != expected["date"]:
            raise ValueError("The opening pictures show a different date")
    matched_layout = (
        all(walls.values())
        and walls["release"]["walls_sha256"] == walls["trial"]["walls_sha256"]
    )
    clean = all(
        result[k]["clean_delivery"] and result[k]["drawn_game_frames"] == schedule["seconds"] * 20
        for k in ("release", "trial")
    )
    qualifying = bool(
        clean
        and matched_layout
        and result["release"]["seed"] == result["trial"]["seed"]
        and result["release"]["seed"] == expected.get("seed", result["release"]["seed"])
        and walls["release"]["walls_sha256"] == expected.get("settled_walls_sha256", walls["release"]["walls_sha256"])
        and result["identical_prefix"]
        and all(
            result[k]["best"] is not None and result[k]["score_reader_differences"] == 0
            for k in ("release", "trial")
        )
    )
    # The legacy flag requires an opening captured before the first movement. Old runs may
    # lack that optional receipt. The matched dated walls here are checked on original JPEGs.
    result["pre_move_opening_receipt_valid"] = result.pop("valid_comparison")
    return {
        "board": board,
        "date": expected["date"],
        "order": expected["order"],
        "complete_clock": clean,
        "valid_comparison": qualifying,
        "settled_first_floor": walls,
        "final_pictures": end,
        "comparison": result,
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stages", type=Path)
    parser.add_argument("games", type=Path)
    parser.add_argument("board")
    parser.add_argument("output", type=Path)
    parser.add_argument("--builds", type=Path, default=HERE / "builds.json")
    parser.add_argument("--schedule", type=Path, default=HERE / "schedule.json")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = audit(args.stages.resolve(), args.games.resolve(), args.board, builds=args.builds,
                   schedule_file=args.schedule)
    if args.check:
        assert result == read(args.output)
    else:
        args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
