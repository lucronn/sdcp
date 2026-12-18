"""Recalculate paired movement, photographed cash and survival from recorded readings."""

import gzip
import hashlib
import itertools
import json
import lzma
import sys
from io import BytesIO
from math import dist
from pathlib import Path
from statistics import median, quantiles

from PIL import Image, ImageChops, ImageFilter
from practice_hud import confirmed_flight_earnings, pictured_panel, read_panel

SEEDS = (181207, 181223, 181241)
SIDES = ("base", "variant")


def movement_masks(jpeg):
    """Return the two observed masks the player locator consumes."""
    with Image.open(BytesIO(jpeg)) as source:
        size = (200, round(200 * source.height / source.width))
        source.draft("RGB", size)
        image = source.convert("RGB")
        if image.size != size:
            image = image.resize(size, Image.Resampling.BILINEAR)
    red, green, blue = image.split()
    white = ImageChops.darker(ImageChops.darker(red, green), blue).point(
        lambda x: 255 if x > 160 else 0
    )
    hull = ImageChops.darker(
        ImageChops.subtract(green, red).point(lambda x: 255 if x > 15 else 0),
        ImageChops.subtract(green, blue).point(lambda x: 255 if x > 36 else 0),
    )
    hull.paste(0, (0, 0, size[0], (36 * size[0] + 1599) // 1600))
    return white, hull


def locate_ship(white, hull):
    density = ImageChops.darker(white, hull.filter(ImageFilter.BoxBlur(2)))
    peak = density.getextrema()[1]
    if peak < 23:
        return None
    y, x = divmod(density.tobytes().index(peak), white.width)
    return [x, y]


def verify_pixels(folder, rows):
    with lzma.open(folder / "pixels.xz", "rb") as stream:
        for row in rows:
            panel = Image.frombytes("RGB", (750, 45), stream.read(750 * 45 * 3))
            hud = read_panel(panel)
            assert all(row.get(k) == hud.get(k) for k in ("cash", "ships"))
            for field in ("ship", "middle"):
                if field == "middle" and row["middle_seconds"] is None:
                    continue
                masks = [
                    Image.frombytes("1", (200, 125), stream.read(3125)).convert("L")
                    for _ in range(2)
                ]
                assert row[field] == locate_ship(*masks)
        assert not stream.read(1)


def matched_motion(rows):
    # Both estimators get the same future picture, under the same actual input.
    samples = []
    for previous, current, following in zip(rows, rows[1:], rows[2:]):
        if (
            previous.get("ships") is None
            or len({r.get("ships") for r in (previous, current, following)}) != 1
        ):
            continue
        if (
            not all(r.get("ship") is not None for r in (previous, current, following))
            or current.get("middle") is None
        ):
            continue
        elapsed = current["seconds"] - previous["seconds"]
        next_interval = following["seconds"] - current["seconds"]
        age = current["seconds"] - current["middle_seconds"]
        if not (
            0.15 <= elapsed <= 0.25
            and 0.15 <= next_interval <= 0.25
            and 0.075 <= age <= 0.125
        ):
            continue
        prev, middle, now, future = (
            previous["ship"],
            current["middle"],
            current["ship"],
            following["ship"],
        )
        # Full scale for velocity plausibility is 15 pixels per decision on the 200-wide image.
        # Also discard a discontinuity in the future picture used to check the prediction.
        if (
            dist(prev, now) > 15
            or dist(now, future) > 15 * next_interval / elapsed
            or dist(prev, middle) > 15 * (elapsed - age) / elapsed
            or dist(middle, now) > 15 * age / elapsed
        ):
            continue
        old = [now[i] + (now[i] - prev[i]) * next_interval / elapsed for i in (0, 1)]
        new = [now[i] + (now[i] - middle[i]) * next_interval / age for i in (0, 1)]
        samples.append((dist(future, old), dist(future, new), current["frame"]))
    return samples


def summarize(root):
    root = Path(root)
    results = []
    errors = [[], []]
    baseline_pictures = []
    for seed in SEEDS:
        pair = {}
        for side in SIDES:
            folder = root / str(seed) / side
            with gzip.open(folder / "readings.jsonl.gz", "rt") as stream:
                rows = [json.loads(line) for line in stream]
            harness = json.loads((folder / "harness.json").read_text())
            assert harness["status"] == "ok" and harness["action_error_count"] == 0
            assert len(rows) == harness["steps"] and rows[-1]["seconds"] >= 59.5
            assert all(r["previous_ok"] is not False and not r["dropped"] for r in rows)
            assert all(b["frame"] > a["frame"] for a, b in itertools.pairwise(rows))
            verify_pixels(folder, rows)
            witnesses = json.loads((folder / "originals.json").read_text())
            for witness in witnesses:
                row = next(r for r in rows if r["frame"] == witness["frame"])
                jpeg = (folder / witness["file"]).read_bytes()
                assert hashlib.sha256(jpeg).hexdigest() == row[witness["hash_field"]]
                field = "ship" if witness["hash_field"] == "sha256" else "middle"
                assert row[field] == locate_ship(*movement_masks(jpeg))
                if witness["hash_field"] == "sha256":
                    hud = read_panel(pictured_panel(jpeg))
                    assert all(row.get(k) == hud.get(k) for k in ("cash", "ships"))
            amounts = confirmed_flight_earnings(rows)
            assert amounts["confirmed_dollars"] is not None
            samples = matched_motion(rows)
            assert samples
            for i in (0, 1):
                errors[i].extend(s[i] for s in samples)
            hud = [
                r
                for r in rows
                if isinstance(r.get("ships"), int) and isinstance(r.get("cash"), int)
            ]
            accepted = {r["frame"] for r in rows}
            pair[side] = {
                "cash": amounts["confirmed_dollars"],
                "last_pictured_cash": hud[-1]["cash"],
                "ships": hud[-1]["ships"],
                "last_hud_frame": hud[-1]["frame"],
                "turns": len(rows),
                "frames_seen": harness["frames_seen"],
                "game_seconds": rows[-1]["seconds"],
                "missed_decision_frames": [
                    frame
                    for frame in range(4, rows[-1]["frame"] + 1, 4)
                    if frame not in accepted
                ],
                "starting_picture": rows[0]["sha256"],
                "motion_samples": len(samples),
                "old_error": round(median(v[0] for v in samples), 3),
                "new_error": round(median(v[1] for v in samples), 3),
                "policy_median_ms": round(median(r["policy_ms"] for r in rows), 3),
                "policy_p95_ms": round(
                    quantiles(
                        [r["policy_ms"] for r in rows], n=100, method="inclusive"
                    )[94],
                    3,
                ),
                "recording_median_ms": round(median(r["record_ms"] for r in rows), 3),
            }
            pair[side]["trajectory_sha256"] = hashlib.sha256(
                "".join(r["sha256"] for r in rows).encode()
            ).hexdigest()
            pair[side]["inputs"] = {
                r["frame"]: (r["sha256"], r.get("middle_sha256"), r["keys"])
                for r in rows
            }
            if side == "base":
                baseline_pictures.append({r["frame"]: r["sha256"] for r in rows})
        left, right = pair["base"], pair["variant"]
        assert left["starting_picture"] == right["starting_picture"]
        assert left["last_hud_frame"] == right["last_hud_frame"], (
            "Compare survival at equal game clocks"
        )
        keys_a = left.pop("inputs")
        keys_b = right.pop("inputs")
        overlap = sorted(keys_a.keys() & keys_b.keys())
        differing = sum(keys_a[f][2] != keys_b[f][2] for f in overlap)
        direct = next(
            (
                f
                for f in overlap
                if keys_a[f][:2] == keys_b[f][:2] and keys_a[f][2] != keys_b[f][2]
            ),
            None,
        )
        results.append(
            {
                "seed": seed,
                **pair,
                "different_movement_choices": differing,
                "first_same_picture_different_move_frame": direct,
                "pictures_and_keys_match_before_first_change": (
                    all(
                        f in keys_a and f in keys_b and keys_a[f] == keys_b[f]
                        for f in range(4, direct, 4)
                    )
                    if direct is not None
                    else None
                ),
                "first_moves": (
                    [keys_a[direct][2], keys_b[direct][2]]
                    if direct is not None
                    else None
                ),
            }
        )
    totals = {
        side: {
            k: sum(pair[side][k] for pair in results)
            for k in ("cash", "ships", "turns")
        }
        for side in SIDES
    }
    gates = {
        "cash_total": totals["variant"]["cash"] > totals["base"]["cash"],
        "cash_wins": sum(r["variant"]["cash"] > r["base"]["cash"] for r in results)
        >= 2,
        "cash_floor": all(
            r["variant"]["cash"] >= 0.75 * r["base"]["cash"] for r in results
        ),
        "ships": totals["variant"]["ships"] >= totals["base"]["ships"],
        "motion": median(errors[1]) < median(errors[0]),
    }
    shared = set.intersection(*(set(frames) for frames in baseline_pictures))
    distinct = sum(
        len({frames[f] for frames in baseline_pictures}) == len(SEEDS) for f in shared
    )
    return {
        "pairs": results,
        "totals": totals,
        "motion_samples": len(errors[0]),
        "baseline_frames_distinct_across_all_three_seeds": distinct,
        "common_frames_compared": len(shared),
        "median_error_pixels": [round(median(v), 3) for v in errors],
        "selection": gates,
        "selected": "variant" if all(gates.values()) else "base",
    }


if __name__ == "__main__":
    summary = summarize(
        Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("episodes")
    )
    print(json.dumps(summary, indent=2))
