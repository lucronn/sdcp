"""Verify a ten-minute game from the original organizer camera, inputs and score row."""

import argparse
import json
import math
import sys
from collections import Counter
from io import BytesIO
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pictured-mining"))
from audit import assess, read

sys.path.pop(0)

DURATION = 600
DAY = "2026-08-16"
SALT = "mine-full-shift-aug16"


class BattleHistory:
    def __init__(self):
        self.segments = []
        self.dialogs = []
        self.controls = {}
        self.previous_frame = None
        self.previous_scene = None
        self.previous_read = None

    def observe(self, packet, row, scene):
        from read_cave_result import read_cave_card

        frame = row["frame"]
        key = row["image_sha256"]
        self.controls.setdefault(scene, Counter())[row["tool"]] += 1
        contiguous = (
            self.previous_frame is not None and frame == self.previous_frame + 4
        )
        if not contiguous or self.previous_scene != scene:
            self.segments.append(
                {
                    "scene": scene,
                    "start": frame,
                    "end": frame,
                    "first_picture": key,
                    "last_picture": key,
                }
            )
        else:
            self.segments[-1].update(end=frame, last_picture=key)
        if scene == "dialog":
            with Image.open(BytesIO(packet["image"])) as image:
                card = read_cave_card(image)
            if row.get("cave_card") is not None:
                assert row["cave_card"] == card
            if card and card["duration_s"] is not None:
                if (
                    contiguous
                    and self.previous_scene == "dialog"
                    and card == self.previous_read
                ):
                    self.dialogs[-1].update(end=frame, last_picture=key)
                else:
                    self.dialogs.append(
                        {
                            "start": frame,
                            "end": frame,
                            "first_picture": key,
                            "last_picture": key,
                            "card": card,
                        }
                    )
            self.previous_read = card
        self.previous_scene, self.previous_frame = scene, frame


def possible_spans(segments):
    """Bound a battle between observed menu or result screens, allowing unknown scenes to be gameplay."""
    since = 0
    spans = []
    for segment in segments:
        if segment["scene"] in ("menu", "dialog"):
            if segment["start"] > since:
                spans.append(
                    {
                        "start": since,
                        "end": segment["start"],
                        "ended_by": segment["scene"],
                    }
                )
            since = segment["end"]
    if since < DURATION * 20:
        spans.append(
            {"start": since, "end": DURATION * 20, "ended_by": "episode budget"}
        )
    return spans


def check_game(root, role):
    from practice_scores import practice_score

    mapping = {"previous": "release", "revised": "trial"}
    folder = root / role
    history = BattleHistory()
    score = assess(
        folder,
        folder / "pictures",
        "B",
        mapping[role],
        game_seconds=DURATION,
        day=DAY,
        salt=SALT,
        observe_scene=history.observe,
    )
    episode = read(folder / "practice.json")
    assert episode["practice_reference"]["rule"] == {
        "metric": "survival_seconds",
        "direction": "maximize",
        "reference": 600,
    }
    (game,) = read(folder / "gga_run_details.json")["per_game_results"]
    segments = history.segments
    battle = [s for s in segments if s["scene"] == "battle"]
    best = max(battle, key=lambda s: s["end"] - s["start"], default=None)
    best_hud = (best["end"] - best["start"]) / 20 if best else None
    assert best_hud == score["survival_s"]
    # The practice score uses the earliest readable result for each visit to the dialog.
    logged_dialogs = episode["cave_survival"]["dialogs"]
    for record in logged_dialogs:
        item = next(
            d for d in history.dialogs if d["start"] <= record["frame"] <= d["end"]
        )
        assert item["card"] == record["card"]
    best_printed = max((x["card"]["duration_s"] for x in logged_dialogs), default=None)
    assert best_printed == episode["cave_survival"]["best_displayed_defeat_duration_s"]
    score_input = {
        "game": "cavebots",
        "cave_survival": {
            "best_displayed_defeat_duration_s": best_printed,
            "best_battle_hud_interval": {"duration_s": best_hud},
        },
    }
    primary = practice_score(score_input)
    assert primary == episode["practice_score"]
    corroborated = max(
        (d["card"]["duration_s"] for d in history.dialogs if d["end"] > d["start"]),
        default=None,
    )
    span = max(possible_spans(segments), key=lambda s: s["end"] - s["start"])
    upper_s = math.ceil((span["end"] - span["start"]) / 20)
    # A measured in-game victory takes precedence over a survival estimate. The stock
    # practice reader only recognizes defeat. Any unexplained ending is retained.
    endpoints = {
        k: v
        for k, v in (episode["cave_survival"].get("best_battle_hud_interval") or {})
        .get("images", {})
        .items()
    }
    if best:
        assert (
            endpoints["start"]["sha256"] == best["first_picture"]
            and endpoints["end"]["sha256"] == best["last_picture"]
        )
    next_view = next(
        (
            s
            for s in segments
            if best and s["start"] > best["end"] and s["scene"] != "unknown"
        ),
        None,
    )
    following_card = next(
        (
            d["card"]["duration_s"]
            for d in history.dialogs
            if next_view
            and next_view["scene"] == "dialog"
            and next_view["start"] <= d["start"] < d["end"] <= next_view["end"]
        ),
        None,
    )
    last = segments[-1]
    closing_hud = (
        (last["end"] - last["start"]) / 20 if last["scene"] == "battle" else None
    )
    return {
        "notebook": score["notebook"],
        "seed": score["seed"],
        "clean": score["clean"],
        "game_s": episode["game_s"],
        "wall_s": game["render_stats"]["episode_wall_s"],
        "steps": score["turns"],
        "camera_frames": score["camera_frames"],
        "drawn": game["picture_stats"]["drawn"],
        "unique_jpegs": score["distinct_jpegs"],
        "raw_score": score["raw_score"],
        "saved_score": score["saved_score"],
        "practice_score": primary,
        "best_hud_s": best_hud,
        "hud_whole_seconds": math.floor(best_hud) if best_hud is not None else None,
        "best_printed_s": best_printed,
        "corroborated_printed_s": corroborated,
        "defeat_after_longest_hud_s": following_card,
        "closing_hud_s": closing_hud,
        "session_upper_s": upper_s,
        "longest_possible_window": span,
        "best_hud": best,
        "segments": segments,
        "dialog_readings": history.dialogs,
        "scene_counts": score["scene_counts"],
        "controls_by_scene": {
            scene: dict(counts) for scene, counts in history.controls.items()
        },
        "generators": score["generators"],
        "purchases": score["purchases"],
        "excavations": score["excavations"],
        "dig_frames": score["dig_frames"],
    }


def comparison(previous, revised):
    assert previous["seed"] == revised["seed"]
    baseline = previous["practice_score"]["value"]
    trial = revised["practice_score"]["value"]
    delta = (
        round(trial - baseline, 2)
        if trial is not None and baseline is not None
        else None
    )
    clean = previous["clean"] and revised["clean"]
    observed = [
        math.floor(v)
        for v in (revised["closing_hud_s"], revised["corroborated_printed_s"])
        if v is not None
    ]
    lower = max(observed, default=None)
    # The longest possible old battle might be the last, unfinished one. Bound it even
    # when the practice scorecard reports an earlier defeat as its best known result.
    conservative = (
        lower - previous["session_upper_s"] if clean and lower is not None else None
    )
    best_completed = previous["corroborated_printed_s"] is not None and (
        baseline == previous["corroborated_printed_s"]
        or previous["defeat_after_longest_hud_s"] is not None
    )
    return {
        "clean_pair": clean,
        "score_difference_s": delta,
        "conservative_gain_s": conservative,
        "earlier_best_observed_through_defeat": best_completed,
        "registered_gain": bool(
            clean and best_completed and conservative is not None and conservative >= 60
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("practice_source", type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--only", choices=("previous", "revised"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.practice_source.resolve()))
    if args.only:
        score = check_game(args.originals, args.only)
        print(
            json.dumps(
                {
                    k: v
                    for k, v in score.items()
                    if k
                    not in ("dig_frames", "segments", "dialog_readings", "purchases")
                },
                indent=2,
            )
        )
    else:
        games = {
            role: check_game(args.originals, role) for role in ("previous", "revised")
        }
        games["comparison"] = comparison(games["previous"], games["revised"])
        destination = HERE / "results.json"
        if args.write:
            destination.write_text(json.dumps(games, indent=2) + "\n")
        else:
            assert read(destination) == games
        print(games["comparison"], flush=True)
