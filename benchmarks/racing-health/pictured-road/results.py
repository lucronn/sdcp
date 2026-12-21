"""Read the full-field score and reconcile the gateway packets in each archived race."""

import argparse
from collections import Counter
from functools import lru_cache
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "paired-arrows"), str(HERE.parent / "visible-cap")]
from motion import field_bounds
from race_score import read_race_score


def read(path):
    return json.loads(path.read_bytes())


def episode(folder, config, identity, *, save_peak=False):
    archive = folder / "game.tar.gz"
    with archive.open("rb") as fp:
        assert file_digest(fp, "sha256").hexdigest() == read(folder / "gateway.json")["archive_sha256"]
    with tarfile.open(archive) as bundle:
        def data(name):
            return bundle.extractfile(name).read()

        practice = json.loads(data("practice.json"))
        original, = json.loads(data("gga_run_details.json"))["per_game_results"]
        submitted, = pl.read_parquet(BytesIO(data("submission.parquet"))).to_dicts()
        rows = [json.loads(line) for line in data("turns.jsonl").splitlines()]
        packets = json.loads(data("pictures.json"))
        assert practice["notebook_sha256"] == identity and practice["practice_date"] == config["day"]
        assert practice["seed"] == original["seed"] and original["status"] == "ok"
        assert original["steps"] == len(rows) == len(packets) == 149
        assert submitted == practice["gateway_row"] and submitted["score"] == original["normalized_score"]
        assert not practice["agent_errors"] and not original["action_errors"] and not original["dropped"]
        cadence = original["cadence_stats"]
        assert cadence["replies"] == len(rows)
        assert all(not cadence[k] for k in ("refused", "dropped", "reloads", "relaunches"))
        info = packets[0]["info"]
        assert [info["width"], info["height"]] == config["viewport"]
        assert not {"game_id", "title", "genre"}.intersection(info)
        assert all(info[k] == config[k] for k in ("description", "controls"))
        frame_hashes = {round(t * 20): key for packet in packets for t, key in packet["recent"]}
        assert sorted(frame_hashes) == list(range(1, 597))
        unique = set(frame_hashes.values()) | {p["image"] for p in packets}
        pictures = {key: data("pictures/" + key + ".jpg") for key in unique}
        assert all(sha256(blob).hexdigest() == key for key, blob in pictures.items())
        bounds = field_bounds(BytesIO(pictures[packets[0]["image"]]))

        @lru_cache(maxsize=None)
        def score(key):
            with Image.open(BytesIO(pictures[key])) as source:
                assert list(source.size) == config["viewport"]
                field = source.convert("RGB").crop(bounds).resize((256, 256), Image.Resampling.BOX)
            return read_race_score(field)

        different, scored = [], []
        for i, (row, packet) in enumerate(zip(rows, packets, strict=True), 1):
            assert row["frame"] == packet["frame"] == i * 4
            assert row["image_sha256"] == packet["image"] == frame_hashes[row["frame"]]
            if i > 1:
                ack = row["previous"]
                assert ack["ok"] and ack["tool"] == rows[i - 2]["tool"]
            screen, points = score(packet["image"])
            if (screen, points) != (row["race_screen"], row["race_score"]):
                different.append(dict(frame=row["frame"], picture=packet["image"],
                                      recorder=[row["race_screen"], row["race_score"]],
                                      independent=[screen, points]))
            if points is not None:
                scored.append((points, row["frame"]))
        peak = max(v for v, _ in scored)
        witness = practice["racing_peak_picture"]
        receipt_score = practice["practice_score"]["value"]
        if witness is None:
            # The practice recorder requires a started race. A stationary
            # opening card is a separate case: prove the pictured zero on
            # every frame, and keep the unavailable race receipt in the report.
            assert receipt_score is None and peak == 0
            assert all(r["tool"] == "skip" for r in rows)
            assert all(score(key) == ("menu", 0) for key in unique) and len(unique) == 1
            witness = dict(frame=rows[-1]["frame"], sha256=packets[-1]["image"], screen="menu")
            evidence = "unchanged opening card"
        else:
            assert peak == receipt_score == witness["score"]
            evidence = witness["screen"]
        assert frame_hashes[witness["frame"]] == witness["sha256"]
        assert score(witness["sha256"]) == (witness["screen"], peak)
        for name, key in (("opening.jpg", packets[0]["image"]), ("peak.jpg", witness["sha256"]),
                          ("finish.jpg", packets[-1]["image"])):
            if save_peak and name == "peak.jpg":
                (folder / name).write_bytes(pictures[key])
            else:
                assert (folder / name).read_bytes() == pictures[key]
        return dict(seed=practice["seed"], viewport=config["viewport"], seconds=practice["game_s"],
                    decisions=len(rows), gateway_frames=len(frame_hashes), independent_score_agreements=len(rows)-len(different),
                    different_score_readings=different, peak=peak, peak_frame=witness["frame"],
                    finish_score=score(packets[-1]["image"])[1], completed=practice["racing"]["completed_scores"],
                    peak_evidence=evidence, practice_receipt_points=receipt_score, organizer_row=submitted["score"],
                    superseded_input_programs=cadence["replaced"],
                    tools=dict(Counter(r["tool"] for r in rows)))


def compare(*, save_peak=False):
    ids, cases = read(HERE / "identity.json"), read(HERE / "cases.json")
    results = {}
    for name, config in cases.items():
        pair = {role: episode(HERE / (name + "-" + role), config, ids[role], save_peak=save_peak)
                for role in ("installed", "trial")}
        assert pair["installed"]["seed"] == pair["trial"]["seed"]
        assert (HERE / (name + "-installed/opening.jpg")).read_bytes() == (HERE / (name + "-trial/opening.jpg")).read_bytes()
        gain = pair["trial"]["peak"] - pair["installed"]["peak"]
        results[name] = {**pair, "gain": gain, "meets_score_gate": gain >= 15}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = compare(save_peak=not args.check)
    if args.check:
        assert read(HERE / "results.json") == result
        assert all(pair["meets_score_gate"] for pair in result.values())
    print(json.dumps(result, indent=2))
