"""Measure the four normal episodes from their original organizer and control ledgers."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "four-games"),
    str(HERE.parent / "maze-exits"),
    str(HERE.parent),
]
from maze_pixels import counters
from race_score import RaceScores, read_race_score
from road_pixels import track_image

four_games = runpy.run_path(str(HERE.parent / "four-games/check.py"))


def readings(name, rows, receipt, files, pictures):
    if name == "off_line":
        tracker = RaceScores()
        for r in rows:
            tracker.observe(r["frame"], r.get("race_screen"), r.get("race_score"))
        value = tracker.summary()["best_visible"]
        assert value == receipt["racing"]["best_visible"]
        verified = False
        for filename in ("race-peak.jpg", "last-hud.jpg", "last-result.jpg"):
            if filename in files:
                jpeg = (pictures / (files[filename] + ".jpg")).read_bytes()
                scene, score = read_race_score(track_image(jpeg))
                if score == value and scene in ("racing", "menu"):
                    verified = True
                    break
        return (
            value,
            "points",
            "pictured racing score" if verified else "racing ledger",
            False,
        )
    if name == "blarglike":
        h = receipt["displayed_peak"]
        assert max(r["hud"]["score"] for r in rows if r.get("hud")) == h["score"]
        assert files["best.jpg"] == next(
            r["image_sha256"] for r in rows if r["frame"] == h["frame"]
        )
        with Image.open(pictures / (files["best.jpg"] + ".jpg")) as im:
            hud = counters(im.convert("RGB"))
        assert (
            all(hud[k] == h[k] for k in hud)
            and hud["score"] == hud["floor"] * hud["nutrients"]
        )
        return hud["score"], "points", "pictured maze score", False
    if name == "cavebots":
        survival = receipt["cave_survival"]
        interval = survival["best_battle_hud_interval"]
        observed = [dict(frame=r["frame"], scene=r.get("cave_scene")) for r in rows]
        seconds, lower_bound = four_games["cave_seconds"](observed, [])
        assert seconds == interval["duration_s"] and lower_bound
        for side, photo in interval["images"].items():
            frame = interval[side + "_frame"]
            assert (
                files[photo["image"]]
                == photo["sha256"]
                == next(r["image_sha256"] for r in rows if r["frame"] == frame)
            )
        return seconds, "seconds", "continuous battle HUD", True
    normalized = [
        dict(
            frame=r["frame"],
            scene="menu" if r.get("menu") else "",
            cash=r["cash"] if r.get("cash") is not None else "",
            ships=r["ships"] if r.get("ships") is not None else "",
            result_cash=r["result_cash"] if r.get("result_cash") is not None else "",
        )
        for r in rows
    ]
    dollars = four_games["flight_score"](normalized)
    assert dollars == receipt["flight_earnings"]["confirmed_dollars"]
    return dollars, "dollars", "reconciled cash readings", False


def check(folder, identities, role="candidate"):
    with gzip.open(folder / "circuit.json.gz") as stream:
        data = json.load(stream)
    ids = json.loads(identities.read_bytes())
    assert role in ("selected", "candidate")
    assert data["notebook"] == ids[role] and data["agent"] == ids[role + "_agent"]
    assert data["date"] == "2026-07-23"
    ordered = data["order"]
    assert len(ordered) == len(set(ordered)) == 4 and set(ordered) == {
        "off_line",
        "blarglike",
        "cavebots",
        "asteroid_capitalist",
    }
    official = {g["game_id"]: g for g in data["official"]}
    submitted = {
        r["game_id"]: r
        for r in pl.read_parquet(folder / "submission.parquet").to_dicts()
    }
    assert set(submitted) == set(official) == set(ordered)
    summary = {}
    for name in ordered:
        observed = data["games"][name]
        receipt, rows, details = observed["receipt"], observed["turns"], official[name]
        assert (
            receipt["notebook_sha256"] == ids[role]
            and receipt["source_sha256"] == ids[role + "_agent"]
        )
        assert receipt["practice_date"] == data["date"] and receipt["minutes"] == 0.5
        assert (
            receipt["game"] == name
            and details["status"] == "ok"
            and details["seed"] == receipt["seed"]
        )
        assert (
            details["score"] == receipt["raw_score"]
            and receipt["gateway_row"] == submitted[name]
        )
        assert (
            details["render_stats"]["game_s"] == receipt["game_s"] == 30
            and receipt["wall_capped_s"] is None
        )
        assert (
            details["steps"]
            == details["cadence_stats"]["replies"]
            == len(rows)
            == receipt["steps"]
        )
        frames = [r["frame"] for r in rows]
        assert frames == sorted(set(frames)) and set(frames) <= set(range(4, 600, 4))
        missing = sorted(set(range(4, 600, 4)) - set(frames))
        assert receipt["decision_grid"]["unobserved_points"] == len(missing)
        assert all(
            len(bytes.fromhex(r["image_sha256"])) == 32
            and r["frame"] / 20 == r["seconds"]
            for r in rows
        )
        assert sum(bool(r.get("agent_error")) for r in rows) == receipt["agent_errors"]
        catalogue = {r["image_sha256"] for r in rows}
        for _, digest in observed["pictures"]:
            assert (
                digest in catalogue
                and sha256(
                    (folder / "pictures" / (digest + ".jpg")).read_bytes()
                ).hexdigest()
                == digest
            )
        value, unit, description, bound = readings(
            name, rows, receipt, dict(observed["pictures"]), folder / "pictures"
        )
        by_frame = {r["frame"]: r for r in rows}
        gaps = []
        for gap in receipt["decision_grid"]["gap_receipts"]:
            start, following = gap["issued_frame"], gap["next_frame"]
            skipped = list(range(start + 4, following, 4))
            assert set(skipped) <= set(missing)
            assert sum(
                gap[k] for k in ("already_rendered", "wall_clock_only", "unresolved")
            ) == len(skipped)
            gaps.append(
                dict(
                    frame=start,
                    missed=skipped,
                    gateway_round_trip_ms=by_frame[start]["relay_ms"],
                    already_rendered=gap["already_rendered"],
                    wall_clock_only=gap["wall_clock_only"],
                )
            )
        summary[name] = dict(
            seed=details["seed"],
            delivered=len(frames),
            missing=missing,
            gaps=gaps,
            errors=receipt["agent_errors"],
            refused=receipt["refused"],
            dropped=receipt["dropped"],
            official_errors=details["action_errors"],
            official_drops=details["dropped"],
            replaced=details["cadence_stats"]["replaced"],
            value=value,
            unit=unit,
            evidence=description,
            lower_bound=bound,
            gateway_score=submitted[name]["score"],
        )
    total = sum(g["delivered"] for g in summary.values())
    return dict(
        games=summary,
        delivered=total,
        scheduled=596,
        clean=total == 596
        and all(
            not any(
                g[key]
                for key in (
                    "errors",
                    "refused",
                    "dropped",
                    "official_errors",
                    "official_drops",
                    "replaced",
                )
            )
            for g in summary.values()
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "role", nargs="?", choices=("candidate", "selected"), default="candidate"
    )
    parser.add_argument("--identities", type=Path, default=HERE / "identity.json")
    args = parser.parse_args()
    print(json.dumps(check(args.folder, args.identities, args.role), indent=2))
