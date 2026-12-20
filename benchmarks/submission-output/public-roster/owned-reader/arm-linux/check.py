"""Rebuild Linux roster timings and verify the selected notebook, SDK and save artifacts."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parent
sys.path.insert(0, str(OWNER))
from verify import ROSTER, audit_file, digest, games, read


def check_run(folder, registry, options, minutes=None):
    reference = OWNER / "linux"
    assert read(folder / "notebook.json") == read(reference / "notebook.json")
    assert read(folder / "kit.json") == read(reference / "kit.json")
    assert digest(folder / "provenance.json") == digest(reference / "provenance.json")
    for name in ("save-competition", "save-dataset", "participant"):
        assert read(folder / name / "entry.json") == read(
            reference / name / "entry.json"
        )
        if name.startswith("save-"):
            assert audit_file(folder / name / "submission.parquet")["rows"] == [
                {"game_id": "placeholder", "score": 0.0}
            ]
    assert read(folder / "gateway/result.json") == {"Succeeded": True}
    launch = read(folder / "launch.json")
    assert launch["options"] == options and launch["exit_code"] == 0
    system = read(folder / "machine.json")
    assert system["architecture"] == "aarch64" and system["cpus_available"] == 6
    assert (
        system["organizer_zip_sha256"]
        == read(OWNER / "mac/notebook.json")["organizer_zip_sha256"]
    )
    result = games(folder, registry, minutes)
    assert launch["wall_s"] >= result["gateway_wall_s"] > 0
    details = read(folder / "gateway/gga_run_details.json")["per_game_results"]
    by_name = {episode["game_id"]: episode for episode in details}
    for game in result["games"]:
        episode = by_name[game["game"]]
        render = episode.get("render_stats") or {}
        game["drawn_frames"] = (episode.get("picture_stats") or {}).get("drawn")
        game["renderer"] = render.get("gl_renderer")
        game["webgl"] = render.get("webgl")
        if game["drawn_frames"] != game["scheduled_frames"]:
            game["problems"].append("organizer did not draw every scheduled frame")
        if game["browser_relaunches"] != 0 or game["input_timeouts"] != 0:
            game["problems"].append("browser restart or input timeout")
    result["qualified"] = result["participant"]["clean"] and all(
        not game["problems"] for game in result["games"]
    )
    return result


def verify(only_short=False):
    worker = read(HERE / "worker.json")
    assert worker["capture_sha256"] == digest(HERE / "capture.py")
    guest = read(HERE / "short/machine.json")
    assert worker["guest_arch"] == guest["architecture"]
    assert worker["vcpus"] == guest["cpus_available"]
    registry = read(ROSTER / "games.json")
    baseline = games(OWNER / "linux", registry, 0.5)
    short = check_run(HERE / "short", registry, ["--roster-minutes", "0.5"], 0.5)
    old = {g["game"]: g for g in baseline["games"]}
    comparison = []
    for game in short["games"]:
        shared = old[game["game"]]["episode_wall_s"]
        dedicated = game["episode_wall_s"]
        comparison.append(
            {
                "game": game["game"],
                "x86_desktop_wall_s": shared,
                "arm_worker_wall_s": dedicated,
                "wall_time_reduction_percent": round(
                    100 * (shared - dedicated) / shared, 1
                ),
            }
        )
    on_pace = short["qualified"] and all(
        g["episode_wall_s"] <= 42 for g in short["games"]
    )
    report = {"short": short, "comparison": comparison, "short_met_pace": on_pace}
    if not only_short:
        assert on_pace, (
            "The short circuit missed the registered threshold for requesting a full run"
        )
        folder = HERE / "full"
        assert read(folder / "machine.json") == read(HERE / "short/machine.json")
        report["full"] = check_run(folder, registry, ["--public-roster"])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--short", action="store_true")
    args = parser.parse_args()
    print(json.dumps(verify(args.short), indent=2, allow_nan=False))
