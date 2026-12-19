"""Reconcile the ordinary Mac companion with its own pictures, controls and score file."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path[:0] = [
    str(BENCH / sub)
    for sub in ("unfamiliar-paddle", "maze-exits", "ship-motion", "four-games")
]
sys.path.append(str(BENCH))
from check_circuits import circuit
from check_external import contents
from maze_pixels import counters
from practice_hud import confirmed_flight_earnings, pictured_panel, read_panel
from race_score import read_race_score, summarize_races
from road_pixels import track_image


def read_companion(archive, notebook, seconds, practice_date):
    result, journals = circuit(
        archive, notebook, seconds=seconds, practice_date=practice_date
    )
    files = contents(archive)
    practice = json.loads(files["practice.json"])
    raw = json.loads(files["gga_run_details.json"])
    receipts = raw["per_game_results"]
    order = [r["game_id"] for r in receipts]
    assert order == practice["game_order"]
    by_game = {}
    for receipt in receipts:
        name = receipt["game_id"]
        prefix = "games/" + name + "/"
        episode = json.loads(files[prefix + "practice.json"])
        journal = journals[name]
        rows = list(journal.values())
        game = result["games"][name]
        tools = Counter(r["tool"] for r in rows)
        numbers = game["outcome"]
        if name == "off_line":
            peak = episode["racing_peak_picture"]
            jpeg = files[prefix + peak["image"]]
            assert (
                sha256(jpeg).hexdigest()
                == peak["sha256"]
                == journal[peak["frame"]]["image_sha256"]
            )
            _, value = read_race_score(track_image(jpeg))
            points = summarize_races(
                (r["frame"], r["race_screen"], r["race_score"])
                for r in rows
                if "race_screen" in r
            )
            assert value == numbers["points"] == points["best_visible"]
        elif name == "blarglike":
            with Image.open(BytesIO(files[prefix + "best.jpg"])) as image:
                assert counters(image)["score"] == numbers["points"]
        elif name == "asteroid_capitalist":
            assert (
                confirmed_flight_earnings(rows)["confirmed_dollars"]
                == numbers["dollars"]
            )
            assert (
                read_panel(pictured_panel(files[prefix + "last-hud.jpg"]))["cash"]
                == numbers["last_dollars"]
            )
        render = receipt["render_stats"]
        by_game[name] = dict(
            seconds=episode["game_s"],
            episode_wall_s=render["episode_wall_s"],
            game_seconds_per_wall_second=render["speed"],
            wall_allowance_s=render["wall_s"],
            scheduled=game["turns"] + game["missed"],
            replies=game["turns"],
            unanswered=game["missed"],
            tools=dict(sorted(tools.items())),
            seed=game["seed"],
            refused=game["refused"],
            dropped=game["dropped"],
            player_errors=game["errors"],
            organizer_score=game["organizer_score"],
            pictured=numbers,
        )
    return dict(notebook=result["served"]["notebook"], game_order=order, games=by_game)


def check():
    stock = json.loads((HERE / "stock.json").read_bytes())
    result = read_companion(HERE / "mac-public.tar.xz", stock["notebook"], 600, None)
    assert result["game_order"] == stock["game_order"]
    assert all(
        result["games"][g["game_id"]]["seed"] == g["seed"] for g in stock["games"]
    )
    return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
