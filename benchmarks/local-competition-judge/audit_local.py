# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "pillow==13.0.0", "playwright==1.60.0", "ipython", "polars", "pandas", "pyarrow",
#   "grpcio", "grpcio-tools", "numpy", "pydantic>=2", "opentelemetry-api",
# ]
# ///
"""Independently reconcile a local judge report with its saved game and input evidence."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

from judge_schedule import HERE, SAMPLES, camera_sources, digest, read, save, verify_kit
from local_judge import aggregate


def check_pictures(value, directory, seen):
    if isinstance(value, list):
        for item in value:
            check_pictures(item, directory, seen)
    if not isinstance(value, dict):
        return
    if "image" in value and "sha256" in value and isinstance(value["image"], str):
        name, expected = value["image"], value["sha256"]
        path = (directory / name).resolve()
        if not path.is_relative_to(directory.resolve()) or seen.setdefault(name, expected) != expected:
            raise ValueError(f"Conflicting evidence picture {name}")
        if digest(path) != expected:
            raise ValueError(f"Altered evidence picture {name}")
    for item in value.values():
        if isinstance(item, (dict, list)):
            check_pictures(item, directory, seen)


def verify_camera_scores(episode, folder, turns):
    """Rebuild each published counter from its game ledger and retained photographs."""
    game = episode["game"]
    if game == "off_line":
        from agent import track_image
        from practice_notebook import racing_samples
        from race_score import read_race_score, summarize_races

        if summarize_races(racing_samples(turns)) != episode["racing"]:
            raise ValueError("Off Line's reported score differs from the camera ledger")
        peak = episode["racing_peak_picture"]
        if peak:
            raw = (folder / peak["image"]).read_bytes()
            if (read_race_score(track_image(raw)) != (peak["screen"], peak["score"])
                    or peak["score"] != episode["racing"]["best_visible"]):
                raise ValueError("Off Line's peak photo disagrees with the score")
    elif game == "blarglike":
        from dungeon_feedback import counter_state
        from dungeon_movement import pictured_hud
        from practice_scores import practice_score

        highest = max((t["hud"]["score"] for t in turns if counter_state(t.get("hud"))), default=None)
        if highest != practice_score(episode)["value"]:
            raise ValueError("Blarglike's peak differs from the HUD ledger")
        for attempt in episode["maze_attempts"] or ():
            for key in ("opening", "peak", "depletion"):
                photo = attempt.get(key)
                if photo and photo.get("image"):
                    hud = pictured_hud((folder / photo["image"]).read_bytes())
                    if hud != {field: photo[field] for field in ("floor", "nutrients", "battery", "score")}:
                        raise ValueError("Blarglike's HUD photo disagrees with the ledger")
    elif game == "cavebots":
        from PIL import Image
        from cave_practice import scene, summarize
        from read_cave_result import read_cave_card

        rows = []
        for turn in turns:
            row = dict(t=turn["seconds"], frame=turn["frame"], scene=turn["cave_scene"],
                       grid_frames=turn["grid_frames"])
            if "cave_card_image" in turn:
                row["image"] = turn["cave_card_image"]
                with Image.open(folder / row["image"]) as photo:
                    row["card"] = read_cave_card(photo)
                if row["card"] != turn["cave_card"]:
                    raise ValueError("Cavebots' printed clock differs from the camera ledger")
            rows.append(row)
        observed = summarize(rows)
        saved = dict(episode["cave_survival"])
        interval = saved["best_battle_hud_interval"]
        if interval and "images" in interval:
            saved["best_battle_hud_interval"] = {k: v for k, v in interval.items() if k != "images"}
            for ref in interval["images"].values():
                if scene((folder / ref["image"]).read_bytes()) != "battle":
                    raise ValueError("Cavebots' interval endpoint differs from the battle HUD")
        if saved != observed:
            raise ValueError("Cavebots' reported duration differs from the camera ledger")
    elif game == "asteroid_capitalist":
        from practice_hud import confirmed_flight_earnings, pictured_panel, read_flight_menu, read_panel

        saved = episode["flight_earnings"]
        closing = saved.get("closing_cash", {}).get("pictures", [])
        frames = [(p["seconds"], (folder / p["image"]).read_bytes()) for p in closing]
        if confirmed_flight_earnings(turns, closing_frames=frames) != saved:
            raise ValueError("Asteroid Capitalist's balance differs from the flight ledger")
        witnesses = episode["flight_balance_pictures"]
        files = {}
        for leg, recorded in zip(saved["legs"], witnesses["legs"], strict=True):
            if (leg["first_s"], leg["last_s"]) != (recorded["first_s"], recorded["last_s"]):
                raise ValueError("Asteroid Capitalist's pictured life differs from its ledger")
            for label, refs in recorded["pictures"].items():
                for ref in refs:
                    key = ref["sha256"]
                    if key not in files:
                        raw = (folder / "flight-balances" / (key + ".jpg")).read_bytes()
                        if sha256(raw).hexdigest() != key:
                            raise ValueError("Asteroid Capitalist's balance picture changed")
                        files[key] = read_panel(pictured_panel(raw)) or read_flight_menu(raw)
                    hud = files[key]
                    if ((label == "opening" and leg["started_at_zero"] and (hud.get("cash"), hud.get("ships")) != (0, 8))
                            or (label == "peak" and hud.get("cash") != leg["confirmed_peak"])
                            or (label == "result" and hud.get("result_cash") != leg["result_cash"])):
                        raise ValueError("Asteroid Capitalist's photographed balance differs from its ledger")
        if len(files) != witnesses["unique_pictures"]:
            raise ValueError("Asteroid Capitalist's picture count differs from its receipt")
        return len(files)
    return 0


def audit(case, kit, runner, registration, camera_lock):
    import polars as pl

    schedule = read(registration)
    verify_kit(kit, schedule)
    if camera_sources(runner.parent) != read(camera_lock):
        raise ValueError("The camera referees differ from the registered sources")
    sys.path[:0] = [str(kit), str(runner.parent)]
    from gga import scoring
    from kaggle_evaluation.gga_gateway import _evaluation_order
    from practice_references import game_reference

    report, entry = read(case / "judge.json"), read(case / "run.json")
    if any(report.get(k) != value for k, value in entry.items()):
        raise ValueError("Run metadata differs from the completed report")
    if (digest(case / "participant.ipynb") != entry["notebook_sha256"]
            or digest(registration) != entry["registration_sha256"] or digest(runner) != entry["practice_runner_sha256"]
            or entry.get("camera_source_sha256", digest(camera_lock)) != digest(camera_lock)):
        raise ValueError("Participant, judge registration or practice runner differs from the receipt")
    results = read(case / "gga_run_details.json")["per_game_results"]
    table = pl.read_parquet(case / "submission.parquet").to_dicts()
    ordered = _evaluation_order(schedule["registry"]["games"])
    if ([r["game_id"] for r in results] != ordered or [r["game"] for r in report["per_game"]] != ordered
            or len(table) != 16 or {r["game_id"]: r["score"] for r in table} !=
            {r["game_id"]: r["normalized_score"] for r in results}):
        raise ValueError("Incomplete or mismatched gateway output")
    confirmed = pictured = openings = 0
    for result, measured in zip(results, report["per_game"], strict=True):
        name = result["game_id"]
        folder = case / "games" / name
        if (folder / "retry").is_dir():
            folder = folder / "retry"
        ledger = folder / "turns.jsonl"
        turns = [json.loads(line) for line in ledger.read_bytes().splitlines()] if ledger.is_file() else []
        frames = [row["frame"] for row in turns]
        for row in turns:
            if row["fps"] != 20 or row["grid_frames"] != 4 or row["frame"] != round(20 * row["seconds"]):
                raise ValueError(f"{name}: unexpected observation clock")
            if row["seconds"] <= 12:
                path = folder / "opening" / f'{row["frame"]:05d}.jpg'
                if digest(path) != row["image_sha256"]:
                    raise ValueError(f"{name}: altered opening photo at frame {row['frame']}")
                openings += 1
        accepts = sum(b["previous"].get("ok") is True and not b["previous"].get("dropped")
                      and not b["previous"].get("error") and b["previous"].get("frame") == b["frame"]
                      and a["tool"] == b["previous"].get("tool") for a, b in zip(turns, turns[1:]))
        render = result.get("render_stats", {})
        seconds = render.get("game_s")
        missed = max(0, math.ceil(seconds * 5) - 1 - len(turns)) if seconds is not None else None
        if (frames != sorted(set(frames)) or any(f <= 0 or f % 4 for f in frames)
                or accepts != measured["confirmed_input_receipts"] or len(turns) != measured["recorded_decisions"]
                or missed != measured["missed_slots"] or measured["steps"] != result["steps"]
                or measured["possible_followups"] != max(0, len(turns) - 1) or measured["game_seconds"] != seconds
                or measured["scoring"] != schedule["registry"]["games"][name]["scoring"]
                or measured["refused"] != result.get("action_errors") or measured["dropped"] != result.get("dropped")
                or measured["agent_errors"] != sum("agent_error" in t for t in turns)
                or result["status"] != measured["status"] or result.get("score") != measured["gateway_score"]
                or result.get("seed") != measured["seed"] or render != measured["render"]):
            raise ValueError(f"{name}: gateway and input ledgers disagree")
        confirmed += accepts
        if result["status"].startswith("skipped:") or result.get("crashed_twice"):
            if any(r["normalized"] != 0 for r in measured["readings"].values()):
                raise ValueError(f"{name}: an organizer skip or double crash must score zero")
            continue
        if name in SAMPLES:
            if not measured["readings"]:
                continue
            sample = read(folder / "sample-measurement.json")
            evidence = {}
            check_pictures(sample["episode"], folder, evidence)
            episode = sample["episode"]
            if (episode["game"] != name or episode["notebook_sha256"] != entry["notebook_sha256"]
                    or episode["seed"] != result["seed"] or episode["steps"] != len(turns)
                    or episode["game_s"] != seconds or episode["minutes"] != entry["requested_game_seconds"] / 60):
                raise ValueError(f"{name}: the published-game camera record belongs to another episode")
            pictured += len(evidence) + verify_camera_scores(episode, folder, turns)
            ref = game_reference(sample["episode"], schedule["registry"]["games"], scoring)
            if ref != sample["reference"]:
                raise ValueError(f"{name}: independent camera regrade differs")
            for key, value in ref["comparisons"].items():
                expected = dict(value, lower_bound=bool(value["lower_bound"] or measured["missed_slots"]
                                                        or len(turns) != result["steps"]))
                if expected != measured["readings"].get(key):
                    raise ValueError(f"{name}/{key}: camera value or bound differs")
        else:
            raw, norm = result.get("fixture_best"), result.get("score")
            rule = schedule["registry"]["games"][name]["scoring"]
            if raw is not None and norm is not None and not math.isclose(
                    norm, scoring.normalize(raw, rule["reference"], rule["direction"], scoring.floor_of(rule)),
                    abs_tol=1e-9):
                raise ValueError(f"{name}: substitute raw counter and organizer score differ")
            expected_score = norm if result.get("state") not in (None, "unavailable") else None
            value = measured["readings"]["observed"]
            if (value["value"] != raw or value["normalized"] != expected_score
                    or value["lower_bound"] != bool(render.get("reader_lost") or render.get("observer_failures"))):
                raise ValueError(f"{name}: the reported substitute reading differs from the referee")
    if any(aggregate(report["per_game"], k) != report["scenarios"][k]
           for k in ("sum_across_lives", "highest_single_balance")):
        raise ValueError("The reported scenario range differs from the sixteen game measurements")
    return dict(report_sha256=digest(case / "judge.json"), notebook_sha256=entry["notebook_sha256"],
                games=len(ordered), confirmed_input_receipts=confirmed, checked_camera_files=pictured,
                checked_opening_frames=openings, game_seconds=entry["requested_game_seconds"],
                capture_judge_sha256=entry["judge_sha256"], capture_camera_lock_recorded="camera_source_sha256" in entry,
                camera_source_sha256=digest(camera_lock), audit_source_sha256=digest(Path(__file__)),
                gateway_parquet_sha256=digest(case / "submission.parquet"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("case", "kit", "runner", "output"):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    cli.add_argument("--registration", type=Path, default=HERE / "judge-registration.json")
    cli.add_argument("--camera-lock", type=Path, default=HERE / "judge-camera-sources.json")
    args = cli.parse_args()
    evidence = audit(args.case, args.kit, args.runner, args.registration, args.camera_lock)
    save(args.output, evidence)
    print(json.dumps(evidence, indent=2))
