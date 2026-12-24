"""Show how three recorded players spent the final five seconds of the January maze."""

from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from PIL import Image

from january_window import window
from three_players import camera_frame, closeup, read, write_video

HERE = Path(__file__).resolve().parent
RELEASE, TRIAL = "january-released", "january-trial"


def different(left, right):
    for a, b in zip(left, right, strict=True):
        if a["frame"] != b["frame"]:
            raise ValueError("The closing game clocks differ")
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            return {"frame": a["frame"], "seconds": a["frame"] / 20,
                    "same_picture": a["picture"] == b["picture"],
                    "before": a["params"], "after": b["params"]}
    return None


def film_frames(tracks, pictures, confirmed, splits, missed):
    @lru_cache(maxsize=18)
    def image(key):
        path = pictures / (key + ".jpg")
        return closeup(path).resize((396, 248), Image.Resampling.LANCZOS)

    labels = ("Repeat control", "Earlier stair-first run", "Repeat candidate")
    subtitle = f"January practice. The repeat control missed {missed} scheduled turns." if missed else "January practice. Each player finished every scheduled turn."
    previous = [None] * 3
    for rows in zip(*tracks, strict=True):
        frame = rows[0]["frame"]
        panels = []
        for i, row in enumerate(rows):
            live = row["hud"].get("score") is not None
            if live:
                previous[i] = row["hud"]
            key = row["params"].get("key", "Wait").removeprefix("Arrow")
            panels.append((labels[i], image(row["picture"]), previous[i], live, key))
        caption = "Each flower adds one nutrient. Each staircase adds one floor."
        hold = 4
        if frame == 11900:
            caption = "The organizer gives each player one decision every 0.2 game seconds."
            hold = 20
        for name, pair in (("repeat control", (0, 2)), ("earlier stair-first player", (1, 2))):
            split = splits[name]
            if split and frame == split["frame"] and split["same_picture"]:
                a, b = pair
                caption = (f"Same picture. The {name} chose {panels[a][-1].lower()}. "
                           f"The new player chose {panels[b][-1].lower()}.")
                hold = 32
        if frame == 11996:
            caption = "Highest scores seen twice were " + ", ".join(f"{n:,}" for n in confirmed[:2])
            caption += f" and {confirmed[2]:,}, left to right."
            hold = 45
        yield camera_frame("Five seconds left in the maze", f"{frame / 20:.1f} / 600 s",
                           subtitle,
                           panels, caption), hold


def render(source, earlier_archive, current_archive, output):
    sys.path.insert(0, str(source.resolve()))
    comparison = read(HERE / "mac-january.json")
    old = read(HERE.parents[1] / "results.json")["pairs"]["paired_january"]
    proof = read(HERE / "january-verification.json")
    recent = comparison["comparison"]
    if not proof["restored_scorecard_matches"] or not old["valid_comparison"]:
        raise ValueError("The original cameras must have verified scorecards")
    for player in (recent["release"], recent["trial"], old["trial"]):
        if (player["seed"] != old["release"]["seed"] or player["drawn_game_frames"] != 12000
                or player["game_seconds"] != 600 or player["score_reader_differences"] or not player["best"]):
            raise ValueError("The recording lacks the expected January clock, board or pictured score")
    if recent["trial"]["missing_decisions"] or old["trial"]["missing_decisions"]:
        raise ValueError("A candidate camera missed a scheduled turn")
    missed = recent["release"]["missing_decisions"]
    prior_digest = read(HERE.parents[1] / "archives.json")[earlier_archive.name]["sha256"]
    with TemporaryDirectory() as directory:
        pictures = Path(directory)
        historical = window(earlier_archive, prior_digest, [RELEASE, TRIAL], pictures)
        current = window(current_archive, read(HERE / "january-archive.json")["sha256"],
                         [RELEASE, TRIAL], pictures)
        tracks = current[RELEASE], historical[TRIAL], current[TRIAL]
        splits = {name: different(track, current[TRIAL])
                  for name, track in zip(("repeat control", "earlier stair-first player"), tracks[:2])}
        confirmed = [recent["release"]["best"]["score"], old["trial"]["best"]["score"], recent["trial"]["best"]["score"]]
        write_video(output, film_frames(tracks, pictures, confirmed, splits, missed))
        files = list(pictures.glob("*.jpg"))
        return {"paired_release_comparison_valid": comparison["valid_comparison"],
                "repeat_control_missing_decisions": missed,
                "first_different_moves_in_window": splits, "highest_confirmed": confirmed,
                "last_decision_scores": [t[-1]["hud"].get("score") for t in tracks],
                "earlier_and_current_control_windows_match": historical[RELEASE] == current[RELEASE],
                "decision_frames_per_player": len(tracks[0]), "distinct_window_pictures": len(files),
                "window_picture_bytes": sum(p.stat().st_size for p in files)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("source", "earlier_archive", "current_archive", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    print(json.dumps(render(a.source, a.earlier_archive, a.current_archive, a.output), indent=2))
