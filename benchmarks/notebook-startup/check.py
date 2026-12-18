"""Recalculate the startup comparison and read the final race score from original JPEGs."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
from statistics import median

LIBS = {
    "clear_search_v1.so",
    "merge_board_v1.so",
    "change_grid_v1.so",
    "mask_windows_v1.so",
    "race_resize_v1.so",
    "jpeg_rows_v1.so",
}


def read(path):
    return json.loads(path.read_text())


def race(folder, hashes):
    from race_score import RaceScores, read_race_score
    from road_pixels import track_image

    receipt = read(folder / "run.json")
    assert (
        receipt["notebook_sha256"] == hashes[folder.name]
        and receipt["source_sha256"] == hashes["agent"]
    )
    assert (
        receipt["game"] == "off_line"
        and receipt["game_s"] == 30
        and receipt["organizer_status"] == "ok"
    )
    assert receipt["agent_errors"] == receipt["refused"] == receipt["dropped"] == 0
    assert receipt["score_rows"] == [receipt["gateway_row"]]
    with gzip.open(folder / "turns.jsonl.gz", "rt") as f:
        rows = list(map(json.loads, f))
    assert len(rows) == receipt["steps"] == 149 and [r["frame"] for r in rows] == list(
        range(4, 600, 4)
    )
    score = RaceScores()
    for row in rows:
        previous = row["previous"] or {}
        assert (
            previous.get("ok") is not False
            and not previous.get("dropped")
            and not previous.get("error")
        )
        score.observe(row["frame"], row["race_screen"], row["race_score"])
    peak = score.peak
    assert peak is not None
    photo = False
    for digest, name in receipt["pictures"].items():
        assert Path(name).name == name
        blob = (folder / name).read_bytes()
        assert hashlib.sha256(blob).hexdigest() == digest
        candidates = [r for r in rows if r["image_sha256"] == digest]
        observed = read_race_score(track_image(blob))
        assert candidates and any(
            (r["race_screen"], r["race_score"]) == observed for r in candidates
        )
        if observed == (peak["screen"], peak["score"]):
            photo = True
    assert photo, "The archived pictures do not confirm the peak"
    return rows, receipt, peak["score"]


def evaluate(data):
    hashes = read(data / "notebooks.json")
    summary = {"notebooks": hashes, "hosts": {}}
    qualified = True
    for host in ("mac", "linux"):
        folder = data / host
        measurements = read(folder / "timings.json")
        samples = measurements["pairs"]
        assert len(samples) == 6
        for n, pair in enumerate(samples):
            assert pair["order"] == (
                ["base", "variant"] if n % 2 == 0 else ["variant", "base"]
            )
        for run in [measurements["warmups"], *samples]:
            for side in ("base", "variant"):
                one = run[side]
                assert one["checked_pid"] and one["grpc_ready"] and one["ready_ms"] > 0
                assert (
                    one["notebook_sha256"] == hashes[side]
                    and one["source_sha256"] == hashes["agent"]
                )
                assert set(one["loaded"]) == LIBS
        fail = read(folder / "fallback.json")
        for key, available in (
            ("no_compiler", set()),
            ("one_compile_failed", LIBS - {"race_resize_v1.so"}),
        ):
            row = fail[key]
            assert (
                row["checked_pid"]
                and row["grpc_ready"]
                and row["fallback_matches_pillow"]
            )
            assert (
                row["notebook_sha256"] == hashes["variant"]
                and row["source_sha256"] == hashes["agent"]
                and set(row["loaded"]) == available
            )
        base, variant = (
            median(p[side]["ready_ms"] for p in samples) for side in ("base", "variant")
        )
        wins = sum(p["variant"]["ready_ms"] < p["base"]["ready_ms"] for p in samples)
        a, ra, score_a = race(folder / "games/base", hashes)
        b, rb, score_b = race(folder / "games/variant", hashes)
        assert ra["seed"] == rb["seed"]
        inputs = sum(
            (x["tool"], x["params"]) == (y["tool"], y["params"]) for x, y in zip(a, b)
        )
        pictures = sum(x["image_sha256"] == y["image_sha256"] for x, y in zip(a, b))
        passed = (
            variant <= 0.90 * base
            and wins >= 5
            and score_a == score_b
            and inputs == len(a)
        )
        qualified &= passed
        summary["hosts"][host] = {
            "system": measurements["system"],
            "architecture": measurements["machine"],
            "python": measurements["python"],
            "available_cpus": measurements["available_cpus"],
            "measured_pairs": len(samples),
            "base_median_ms": round(base, 3),
            "variant_median_ms": round(variant, 3),
            "reduction_percent": round((1 - variant / base) * 100, 1),
            "faster_pairs": wins,
            "race_seconds": ra["game_s"],
            "decisions_per_race": len(a),
            "same_inputs": inputs,
            "same_images": pictures,
            "pictured_scores": [score_a, score_b],
            "gateway_scores": [ra["gateway_row"]["score"], rb["gateway_row"]["score"]],
            "game_seed": ra["seed"],
            "qualified": passed,
        }
    summary["selected"] = "variant" if qualified else "base"
    return summary


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=here / "evidence")
    parser.add_argument("--benchmarks", type=Path, default=here.parent)
    options = parser.parse_args()
    sys.path[:0] = [str(options.benchmarks), str(options.benchmarks / "four-games")]
    print(json.dumps(evaluate(options.evidence), indent=2))
