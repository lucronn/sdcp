"""Reconcile the ordinary four-game circuits with their delivered pictures and moves."""

from hashlib import sha256
from io import BytesIO
import json

import polars as pl

from check_external import HERE, contents


def visible_result(game, episode, hud):
    if game == "off_line":
        return {
            "points": episode["racing"]["best_visible"],
            "last_points": hud["score"],
        }
    if game == "blarglike":
        return {
            "points": episode["displayed_peak"]["score"],
            "last_points": hud["score"],
        }
    if game == "cavebots":
        return {
            "last_scene": hud["scene"],
            "paid_buildings": len(episode["cave_builds"]["verified"]),
            "longest_observed_battle_s": episode["cave_survival"][
                "best_battle_hud_interval"
            ]["duration_s"],
        }
    assert game == "asteroid_capitalist"
    return {
        "dollars": episode["flight_earnings"]["confirmed_dollars"],
        "last_dollars": hud["cash"],
    }


PUBLIC_GAMES = {"off_line", "blarglike", "cavebots", "asteroid_capitalist"}


def circuit(
    path,
    identity,
    expected_games=PUBLIC_GAMES,
    seconds=30,
    *,
    practice_date="2026-07-23",
    unscored_maze=None,
):
    files = contents(path)

    def read(name):
        return json.loads(files[name])

    served = read("served.json")
    practice = read("practice.json")
    assert served["notebook"] == practice["notebook_sha256"] == identity
    assert served["agent"] == practice["source_sha256"]
    raw = {
        row["game_id"]: row for row in read("gga_run_details.json")["per_game_results"]
    }
    parquet = {
        row["game_id"]: row
        for row in pl.read_parquet(BytesIO(files["submission.parquet"])).to_dicts()
    }
    games, turns = {}, {}
    for episode in practice.get("episodes", [practice]):
        game = episode["game"]
        directory = "games/" + game + "/" if "episodes" in practice else ""
        assert episode == read(directory + "practice.json")
        assert (
            episode["notebook_sha256"] == served["notebook"]
            and episode["source_sha256"] == served["agent"]
        )
        assert (
            episode["game_s"] == raw[game]["elapsed_s"] == seconds
            and episode.get("practice_date") == practice_date
        )
        assert raw[game]["status"] == "ok" and episode["wall_capped_s"] is None
        assert (
            episode["gateway_row"] == parquet[game]
            and episode["raw_score"] == raw[game]["score"]
        )
        rows = [
            json.loads(line) for line in files[directory + "turns.jsonl"].splitlines()
        ]
        frames = [row["frame"] for row in rows]
        planned = range(4, seconds * 20, 4)
        assert frames == sorted(set(frames)) and set(frames).issubset(planned)
        assert (
            len(rows)
            == episode["steps"]
            == raw[game]["steps"]
            == episode["decision_grid"]["observed_points"]
        )
        grid = episode["decision_grid"]
        assert (grid["first_frame"], grid["last_frame"], grid["grid_frames"]) == (
            frames[0],
            frames[-1],
            planned.step,
        )
        # The recorder counts gaps between its first and last delivered observations.
        recorded_span = range(frames[0], frames[-1] + 1, planned.step)
        assert len(recorded_span) - len(rows) == grid["unobserved_points"]
        turns[game] = {row["frame"]: row for row in rows}
        missing_hud = game == "blarglike" and episode["displayed_peak"] is None
        if missing_hud and unscored_maze is not None:
            hud, outcome = unscored_maze(files, directory, rows)
        else:
            hud = read(directory + "last-hud.json")
            assert (
                sha256(files[directory + "last-hud.jpg"]).hexdigest()
                == turns[game][hud["frame"]]["image_sha256"]
            )
            outcome = visible_result(game, episode, hud)
        if game == "cavebots":
            interval = episode["cave_survival"]["best_battle_hud_interval"]
            assert (
                round(interval["end_s"] - interval["start_s"], 1)
                == interval["duration_s"]
            )
            for edge, image in interval["images"].items():
                digest = sha256(files[directory + image["image"]]).hexdigest()
                assert (
                    digest
                    == image["sha256"]
                    == turns[game][interval[edge + "_frame"]]["image_sha256"]
                )
            for purchase in episode["cave_builds"]["verified"]:
                assert purchase["stone"] - purchase["stone_after"] == purchase["cost"]
                assert (
                    sha256(files[directory + purchase["image"]]).hexdigest()
                    == turns[game][purchase["observed_frame"]]["image_sha256"]
                )
        if game == "blarglike" and not missing_hud:
            peak = episode["displayed_peak"]
            assert (
                sha256(files[directory + "best.jpg"]).hexdigest()
                == turns[game][peak["frame"]]["image_sha256"]
            )
        games[game] = dict(
            turns=len(rows),
            missed=len(planned) - len(rows),
            outcome=outcome,
            refused=episode["refused"],
            dropped=episode["dropped"],
            errors=episode["agent_errors"],
            organizer_score=episode["raw_score"],
            last_hud_frame=hud["frame"],
            seed=episode["seed"],
        )
    assert set(games) == set(raw) == set(parquet) == expected_games
    return dict(
        served=served, turns=sum(g["turns"] for g in games.values()), games=games
    ), turns


def compare(a, b):
    report = {}
    for game, left in a.items():
        right = b[game]
        common = sorted(left.keys() & right.keys())
        equal_pictures = [
            k for k in common if left[k]["image_sha256"] == right[k]["image_sha256"]
        ]

        def action(row):
            return row["tool"], row["params"]

        equal_moves = [k for k in common if action(left[k]) == action(right[k])]
        report[game] = dict(
            common=len(common),
            same_picture=len(equal_pictures),
            same_move=len(equal_moves),
            different_move_on_same_picture=sum(
                action(left[k]) != action(right[k]) for k in equal_pictures
            ),
            first_picture_difference=next(
                (k for k in common if k not in equal_pictures), None
            ),
            first_move_difference=next(
                (k for k in common if k not in equal_moves), None
            ),
            only_control=sorted(left.keys() - right.keys()),
            only_trial=sorted(right.keys() - left.keys()),
        )
    return report


def check():
    books = {"control": json.loads((HERE / "protocol.json").read_bytes())["parent"]}
    for role, name in (("trial", "identity.json"), ("short", "short-identity.json")):
        books[role] = json.loads((HERE / name).read_bytes())["candidate"]
    hosts = {}
    for host in ("mac", "linux"):
        runs = {}
        for role, book in books.items():
            summary, rows = circuit(
                HERE / "circuits" / (host + "-" + role + ".tar.xz"), book
            )
            if role == "control":
                control = rows
            else:
                assert all(
                    runs["control"]["games"][g]["seed"] == record["seed"]
                    for g, record in summary["games"].items()
                )
                summary["versus_control"] = compare(control, rows)
            runs[role] = summary
        hosts[host] = runs
    return hosts


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
