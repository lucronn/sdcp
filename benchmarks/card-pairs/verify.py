"""Recheck card matches in original final screens, input receipts and the four public games."""

import argparse
import gzip
import itertools
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np
import polars as pl
from PIL import Image
from witness import distance, patch

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def pictured_pairs(file, layout):
    pix = np.asarray(Image.open(file).convert("RGB"), dtype=np.float32)
    patches = []
    for y in layout["ys"]:
        for x in layout["xs"]:
            dx, dy = layout["radius"]
            region = pix[y - dy : y + dy, x - dx : x + dx]
            if layout.get("strip"):
                h = layout["strip"]
                region = np.concatenate((region[:h], region[-h:]))
            patches.append(region)
    partners = {}
    for i, a in enumerate(patches):
        if a.std(axis=(0, 1)).max() < 10:
            continue
        scores = sorted((distance(a, b), j) for j, b in enumerate(patches) if i != j)
        if scores[0][0] <= 17 and scores[1][0] - scores[0][0] >= 8:
            partners[i] = scores[0][1]
    return [[i, j] for i, j in partners.items() if j > i and partners.get(j) == i]


def check_witness(folder, reference, rows, index):
    a, other, click, seen, both, retained = reference["frames"]
    target = reference["earlier_and_return_point"]
    new = reference["partner_point"]
    assert a < seen < other < click < both <= retained and target != new
    by_frame = {r["frame"]: r for r in rows}
    for f, coordinate in ((a, target), (other, new), (click, target)):
        r = by_frame[f]
        reply = by_frame[f + 4]["previous"]
        assert r["tool"] == "click" and r["params"] == dict(
            zip(("x", "y"), coordinate, strict=True)
        )
        assert (
            reply["tool"] == "click"
            and reply["ok"]
            and not reply.get("error")
            and not reply.get("dropped")
        )
    assert not any(r["tool"] == "click" for r in rows if other < r["frame"] < click)
    faces = {}
    for f in (a, other, click, seen, both, retained):
        file = folder / "witness" / f"{f}.jpg"
        assert (
            sha256(file.read_bytes()).hexdigest()
            == index[f]
            == reference["originals"][str(f)]
        )
        with Image.open(file) as photo:
            for label, point in (("old", target), ("new", new)):
                faces[f, label] = patch(
                    photo.convert("RGB"), point, reference["radius"]
                )
    metrics = {
        "earlier_face_vs_later_partner": distance(
            faces[seen, "old"], faces[click, "new"]
        ),
        "earlier_face_vs_covered_target": distance(
            faces[seen, "old"], faces[click, "old"]
        ),
        "original_back_vs_covered_target": distance(
            faces[a, "old"], faces[click, "old"]
        ),
        "two_exposed_faces": distance(faces[both, "old"], faces[both, "new"]),
        "retained_vs_exposed": distance(faces[retained, "old"], faces[both, "old"]),
    }
    assert metrics == reference["distances"]
    assert (
        max(metrics[k] for k in metrics if k != "earlier_face_vs_covered_target") < 18
    )
    assert metrics["earlier_face_vs_covered_target"] > 40
    return {
        "earlier_click_s": a / 20,
        "partner_click_s": other / 20,
        "return_click_s": click / 20,
    }


def game(name, review, expected, study=HERE):
    folder = study / name
    o = read(folder / "observations.json")
    g = read(folder / "gateway.json")
    official = read(folder / "gga_run_details.json")["per_game_results"][0]
    practice = read(folder / "practice.json")
    assert practice["notebook_sha256"] == g["notebook"] == o["notebook"] == expected
    assert o["seed"] == g["seed"] == practice["seed"] == official["seed"]
    assert (
        o["salt"] == practice["practice_seed_salt"]
        and practice["practice_date"] == "2026-12-21"
    )
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [
        practice["gateway_row"]
    ]
    assert g["raw_score"] is None and official["score"] is None
    rows = [
        json.loads(r)
        for r in gzip.decompress((folder / "turns.jsonl.gz").read_bytes()).splitlines()
    ]
    packets = json.loads(gzip.decompress((folder / "pictures.json.gz").read_bytes()))
    assert (
        len(rows)
        == len(packets)
        == o["replies"]
        == official["cadence_stats"]["replies"]
    )
    index = {}
    for r, p in zip(rows, packets, strict=True):
        assert (r["frame"], r["image_sha256"]) == (p["frame"], p["image"])
        for when, key in [*p["recent"], (p["seconds"], p["image"])]:
            assert index.setdefault(round(when * 20), key) == key
    for end, f in (("opening", rows[0]["frame"]), ("finish", rows[-1]["frame"])):
        assert (
            sha256((folder / (end + ".jpg")).read_bytes()).hexdigest()
            == o[end]
            == index[f]
        )
    assert read(folder / "replay.json") == {
        "matching_prefix": len(rows),
        "first_change": None,
    }
    missing = sorted(set(range(4, 1200, 4)) - {r["frame"] for r in rows})
    bad = [
        r["frame"]
        for a, r in itertools.pairwise(rows)
        if r["previous"].get("ok") is not True
        or r["previous"].get("tool") != a["tool"]
        or any(r["previous"].get(k) for k in ("error", "dropped", "replaced"))
    ]
    assert missing == o["missing_frames"] and bad == o["bad_receipts"]
    assert o["controls"] == dict(Counter(r["tool"] for r in rows))
    clicks = [r for r in rows if r["tool"] == "click"]
    assert [(r["frame"], [r["params"]["x"], r["params"]["y"]]) for r in clicks] == [
        (c["frame"], c["point"]) for c in o["clicks"]
    ]
    clean = not (
        bad
        or practice["agent_errors"]
        or official["action_errors"]
        or any(
            official["cadence_stats"].get(k, 0)
            for k in ("dropped", "refused", "replaced", "reloads", "relaunches")
        )
    )
    assert (
        clean == o["clean"]
        and len(set(index.values())) == o["original"]["checked_pictures"]
    )
    final_from = max((t for t, k in index.items() if k != o["finish"]), default=0) + 1
    pairs = (
        pictured_pairs(folder / "finish.jpg", review["layout"])
        if review["layout"]
        else []
    )
    assert pairs == review["visible_pairs"]
    w = folder / "witness.json"
    return {
        "replies": len(rows),
        "clean_clock": clean
        and not missing
        and practice["game_s"] == 60
        and practice["wall_capped_s"] is None,
        "clicks": o["controls"].get("click", 0),
        "opening": o["opening"],
        "seed": o["seed"],
        "distinct_pictures": len(set(index.values())),
        "final_picture_from_s": final_from / 20,
        "visible_pairs": len(pairs),
        "complete": bool(
            review["layout"]
            and len(pairs) * 2
            == len(review["layout"]["xs"]) * len(review["layout"]["ys"])
        ),
        "witness": check_witness(folder, read(w), rows, index) if w.exists() else None,
    }


def circuit(identity, study=HERE):
    baseline = HERE.parent / "animated-number-merge/early-turns/full-board"
    previous = json.loads(
        gzip.decompress((baseline / "early-roster.json.gz").read_bytes())
    )
    current = json.loads(
        gzip.decompress((study / "candidate-roster.json.gz").read_bytes())
    )
    assert (
        current["served"]
        == current["receipt"]["notebook_sha256"]
        == identity["candidate"]
    )
    assert previous["served"] == identity["baseline"]
    games = current["receipt"]["game_order"]
    assert (
        games
        == previous["receipt"]["game_order"]
        == ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]
    )
    assert (
        current["receipt"]["practice_date"]
        == previous["receipt"]["practice_date"]
        == "2026-07-23"
    )
    parquet = pl.read_parquet(study / "candidate-roster.parquet").to_dicts()
    results = {}
    for n, name in enumerate(games):
        ref = previous["turns"][name]
        rows = current["turns"][name]
        episode = current["receipt"]["episodes"][n]
        official = current["official"]["per_game_results"][n]
        assert name == episode["game"] == official["game_id"]
        assert (
            episode["notebook_sha256"] == identity["candidate"]
            and episode["source_sha256"] == identity["agent"]
        )
        assert (
            episode["seed"]
            == previous["receipt"]["episodes"][n]["seed"]
            == official["seed"]
        )
        assert (
            episode["gateway_row"] == parquet[n]
            and episode["raw_score"] is None
            and official["score"] is None
        )
        assert len(rows) == official["cadence_stats"]["replies"] == episode["steps"]
        lookup = {r["frame"]: r for r in ref}
        pictures = controls = 0
        for row in rows:
            if row["frame"] not in lookup:
                continue
            r = lookup[row["frame"]]
            pictures += r["image_sha256"] == row["image_sha256"]
            controls += (r["tool"], r["params"]) == (row["tool"], row["params"])
        clean = not (
            episode["agent_errors"]
            or official["action_errors"]
            or any(
                official["cadence_stats"].get(k, 0)
                for k in ("refused", "dropped", "replaced", "relaunches", "reloads")
            )
            or any(
                not r["previous"]["ok"]
                or r["previous"]["error"]
                or r["previous"]["dropped"]
                for r in rows[1:]
            )
        )
        results[name] = {
            "turns": len(rows),
            "same_pictures": pictures,
            "same_controls": controls,
            "clean": clean,
            "all_turns": [r["frame"] for r in rows] == list(range(4, 600, 4)),
            "outcome": episode["practice_score"]["value"],
            "unit": episode["practice_score"]["unit"],
            "lower_bound": episode["practice_score"]["lower_bound"],
        }
    return results


def report():
    identities = read(HERE / "identity.json")
    reviews = read(HERE / "review.json")
    games = {
        name: game(name, review, identities[review["player"]])
        for name, review in reviews.items()
    }
    for name in ("fruit", "emoji"):
        assert games[name + "-base"]["opening"] == games[name + "-trial"]["opening"]
        assert games[name + "-base"]["seed"] == games[name + "-trial"]["seed"]
    roster = circuit(identities)
    requests = read(HERE / "emoji-trial/observations.json")["clicks"]
    assert len(requests) % 2 == 0
    cats = {
        "points": [[310, 390], [530, 390]],
        "two_card_requests": sum(
            sorted([a["point"], b["point"]]) == [[310, 390], [530, 390]]
            for a, b in zip(requests[::2], requests[1::2], strict=True)
        ),
        "last_click_s": requests[-1]["seconds"],
        "last_click_receipt": requests[-1]["acknowledged"],
    }
    gates = {
        "both_completed": all(
            games[k + "-trial"]["complete"] for k in ("fruit", "emoji")
        ),
        "clean_clocks": all(g["clean_clock"] for g in games.values()),
        "memory_witness": any(
            g["witness"] for k, g in games.items() if k.endswith("-trial")
        ),
        "public_compatibility": all(
            g["clean"]
            and g["all_turns"]
            and g["same_pictures"] == g["same_controls"] == 149
            for g in roster.values()
        ),
        "source_tests": identities["source_tests"] == 421 and identities["skips"] == 0,
    }
    return {
        "games": games,
        "public_games": roster,
        "repeated_cats": cats,
        "criteria": gates,
        "qualified": all(gates.values()),
        "installed": identities["baseline"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = report()
    if args.check:
        assert result == read(HERE / "results.json")
    print(json.dumps(result, indent=2))
