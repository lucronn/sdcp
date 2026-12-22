"""Read the original flight pictures and check the organizer's controls and saved scores."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
GAME = "asteroid_capitalist"
SALTS = {"calibration": "pictured-flight-second-departure", "A": "crossing-court-a", "B": "crossing-court-b"}


def read(path):
    return json.loads(path.read_bytes())


def inspect(folder, pictures, case, notebook):
    from practice_hud import confirmed_flight_earnings, pictured_panel, read_flight_menu, read_panel

    episode = read(folder / "practice.json")
    game, = read(folder / "gga_run_details.json")["per_game_results"]
    table, = pl.read_parquet(folder / "submission.parquet").to_dicts()
    packets = read(folder / "pictures.json")
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    seconds = 30 if case == "calibration" else 60
    assert episode["game"] == game["game_id"] == table["game_id"] == GAME
    assert episode["practice_seed_salt"] == SALTS[case] and episode["practice_date"] == "2026-07-23"
    assert episode["notebook_sha256"] == notebook and episode["seed"] == game["seed"]
    assert table == episode["gateway_row"] and table["score"] == game["normalized_score"]
    assert len(rows) == episode["steps"] == game["cadence_stats"]["replies"]
    clean = ([r["frame"] for r in rows] == list(range(4, seconds * 20, 4))
             and episode["game_s"] == seconds and game["status"] == "ok" and not episode["wall_capped_s"]
             and not any(episode[k] for k in ("agent_errors", "refused", "dropped"))
             and not game["action_errors"] and not any(game["cadence_stats"][k]
                 for k in ("replaced", "refused", "dropped", "reloads", "relaunches")))
    seen, photographed, previous = set(), [], None
    for packet, row in zip(packets, rows, strict=True):
        tick = row["frame"]
        assert packet["frame"] == tick and packet["image"] == row["image_sha256"]
        assert len(packet["recent"]) == 4 and packet["recent"][-1] == [tick / 20, packet["image"]]
        for i, (t, key) in enumerate(packet["recent"]):
            assert t == (tick - 3 + i) / 20
            if key not in seen:
                assert sha256((pictures / (key + ".jpg")).read_bytes()).hexdigest() == key
                seen.add(key)
        row["camera_packet"] = packet["recent"]
        jpeg = (pictures / (packet["image"] + ".jpg")).read_bytes()
        visible = read_panel(pictured_panel(jpeg)) or read_flight_menu(jpeg)
        for k in ("cash", "ships", "menu", "result_cash", "cash_candidates", "cash_prefix_candidates"):
            assert visible.get(k) == row.get(k)
        photographed.append(dict(visible, frame=tick, seconds=tick / 20))
        if previous:
            ack = row["previous"]
            clean = clean and (ack.get("ok") is True and ack["tool"] == previous["tool"] and
                               previous["frame"] < ack["run_frame"] <= ack["received_frame"] <= tick and
                               not any(ack.get(k) for k in ("dropped", "replaced", "error", "notice")))
        previous = row
    earnings = confirmed_flight_earnings(photographed)
    assert earnings == episode["flight_earnings"] and earnings["confirmed_dollars"] == episode["practice_score"]["value"]
    lives = [(r["seconds"], r["ships"]) for r in photographed if isinstance(r.get("ships"), int)]
    changes = [list(y) for x, y in zip(lives, lives[1:]) if x[1] != y[1]]
    final_cash = []
    for seconds, image in packets[-1]["recent"]:
        jpeg = (pictures / (image + ".jpg")).read_bytes()
        panel = read_panel(pictured_panel(jpeg)) or read_flight_menu(jpeg)
        final_cash.append([seconds, panel.get("cash")])
    return dict(seed=episode["seed"], clean=bool(clean), decisions=len(rows), cash=earnings["confirmed_dollars"],
                lives_at_end=lives[-1][1] if lives and lives[-1][0] == rows[-1]["seconds"] else None,
                lives_changes=changes, final_camera_cash=final_cash,
                raw_score=game["score"], saved_score=table["score"]), rows


def paired(a, b):
    scores, first = a
    trial, second = b
    assert scores["seed"] == trial["seed"]
    first_key = first_picture = None
    common_opening = common_frames = matching_frames = matching_requests = 0
    for x, y in zip(first, second, strict=True):
        assert x["frame"] == y["frame"]
        same_picture = x["image_sha256"] == y["image_sha256"]
        same_request = (x["tool"], x["params"]) == (y["tool"], y["params"])
        matching_requests += int(same_request)
        for (time_a, key_a), (time_b, key_b) in zip(x["camera_packet"], y["camera_packet"], strict=True):
            assert time_a == time_b
            matching_frames += int(key_a == key_b)
            if key_a != key_b and first_picture is None:
                first_picture = time_a
            if first_key is None:
                common_frames += int(key_a == key_b)
        if first_key is None:
            common_opening += int(same_picture)
            if not same_request:
                first_key = x["seconds"]
    aligned = scores["clean"] and trial["clean"] and (first_picture is None or
               first_key is not None and first_key < first_picture)
    return dict(release=scores, trial=trial, first_different_request=first_key,
                first_different_picture=first_picture, common_decision_pictures_before_request=common_opening,
                common_camera_frames_through_request=common_frames,
                matching_camera_frames=matching_frames, matching_requests=matching_requests,
                opening_aligned=bool(aligned))


def evaluate(root):
    identity = read(HERE / "identity.json")
    data = {}
    for folder in sorted(root.iterdir()):
        if not (folder / "practice.json").is_file():
            continue
        case, role = folder.name.removeprefix("linux-").split("-", 1)
        data[folder.name] = inspect(folder, root / "pictures", case, identity[role])
    pairs = {case: paired(data[case + "-release"], data[case + "-trial"]) for case in ("A","B")}
    if "linux-B-release" in data:
        pairs["linux-B"] = paired(data["linux-B-release"], data["linux-B-trial"])
    calibration = {name: score for name, (score, _) in data.items() if name.startswith("calibration-")}
    calibration_pair = paired(data["calibration-release"], data["calibration-detour"])
    sums = {}
    for role in ("release", "trial"):
        sums[role] = {}
        for field in ("cash", "lives_at_end"):
            values = [pairs[c][role][field] for c in ("A", "B")]
            sums[role][field] = sum(values) if None not in values else None
    qualifies = (all(pairs[c]["opening_aligned"] for c in ("A","B"))
                 and all(value is not None for tally in sums.values() for value in tally.values())
                 and sums["trial"]["cash"] * 100 >= sums["release"]["cash"] * 103
                 and sums["trial"]["lives_at_end"] >= sums["release"]["lives_at_end"])
    return dict(calibration=calibration, calibration_pair=calibration_pair, pairs=pairs,
                totals=sums, qualifies=qualifies)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    sys.path.insert(0, str(a.source.resolve()))
    result = evaluate(a.evidence)
    if a.write:
        (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(HERE / "results.json")
    print(result["totals"], result["qualifies"])
