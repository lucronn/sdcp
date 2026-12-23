"""Read the original Parquet, organizer logs and setup receipts for the two full mazes."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import polars as pl

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "submission-output"))
sys.path.insert(0, str(BENCH / "pictured-minefield/responsive-grid/stock-clock"))
sys.path.insert(0, str(BENCH / "racing-health/car-ink-bounds/stock-linux"))
from cadence import analyze
from clock_budget import game_budget
from submission_output import classify, episode_coverage, participant_health


def read(path):
    return json.loads(path.read_bytes())


def check_probe(probe, result):
    def family(renderer):
        for value in ("swiftshader", "llvmpipe"):
            if value in (renderer or "").lower():
                return value
        return None

    checks = {}
    for profile in ("stock", "mesa"):
        row = probe[profile]
        played = result["runs"][profile]
        matched = (
            row.get("architecture") == result["arch"]
            and row.get("browser") == played["browser"]
            and row.get("browser_sha256") == result["machines"][profile]["browser_sha256"]
            and family(row.get("renderer")) is not None
            and family(row["renderer"]) == family(played["renderer"])
        )
        checks[profile] = {
            **row, "matches_game": matched,
            "passed_probe_rule": matched and 0 < row["wall_s"] <= 30,
        }
    return {"workflow_run": probe["workflow_run"], "profiles": checks}


def game_result(folder):
    gateway = folder / "gateway"
    details = read(gateway / "gga_run_details.json")
    game, = details["per_game_results"]
    row, = classify(pl.read_parquet(gateway / "submission.parquet").to_dicts(), details)["rows"]
    if row["game_id"] != "blarglike" or game["seed"] != 1899057164:
        raise ValueError("Unexpected game or seed in the organizer output")
    render = game["render_stats"]
    if render["headless"] is not True or render["wall_s"] != 840 or render["game_s"] != game["elapsed_s"]:
        raise ValueError("Unexpected headless mode or game clocks")
    log = (gateway / "process.log").read_text()
    if re.findall(r"^\[GGA\] Game (\d+/\d+): (\w+) ", log, re.M) != [("1/1", "blarglike")]:
        raise ValueError("The gateway did not play exactly one maze")
    if "[GGA Gateway] Evaluation complete" not in log or read(gateway / "result.json") != {"Succeeded": True}:
        raise ValueError("The organizer did not finish writing its result")
    player = participant_health(folder / "participant/process.log")
    cadence = game["cadence_stats"]
    clock = analyze(details)["blarglike"]
    pictures = game["picture_stats"]
    reached_frames = round(game["elapsed_s"] * 20)
    coverage = episode_coverage("blarglike", 600, row, game)
    replayed = any(key in game for key in ("first_attempt", "crashed_twice", "replay")) or "The game crashed" in log
    gap = coverage["steps_without_grid_receipt"]
    consistent_replies = gap == 0 or (gap == 1 and render["wall_capped_s"] == game["elapsed_s"])
    clean = (
        player["clean"] and game["status"] == "ok" and not game.get("agent_error") and not replayed
        and game["dropped"] == game["action_errors"] == cadence["refused"] == cadence["dropped"] == 0
        and cadence["relaunches"] == cadence["reloads"] == render["input_timeouts"] == render["hangs"] == 0
        and consistent_replies
    )
    complete_pictures = pictures["drawn"] == reached_frames and pictures["late"] == 0
    delivery = clock["reached_slots"] > 0 and 100 * clock["applied"] >= 99 * clock["reached_slots"]
    complete = (clean and complete_pictures and delivery and not coverage["problems"]
                and reached_frames == 12000 and clock["reached_slots"] == 2999)
    return {
        "renderer": render["gl_renderer"], "browser": render["browser"], "seed": game["seed"],
        "game_s": game["elapsed_s"], "episode_wall_s": render["episode_wall_s"],
        "wall_capped_at_s": render["wall_capped_s"], "budget": game_budget(render, 600),
        "reached_frames": reached_frames, "pictures": pictures, "delivery": clock,
        "participant": player, "clean": clean, "all_reached_pictures_drawn": complete_pictures,
        "delivered_99_percent_reached": delivery, "qualified_ten_minutes": complete,
        "legal_skips": cadence["skipped"], "other_applied_replies": clock["applied"] - cadence["skipped"],
        "replayed": replayed, "raw_score": game["score"], "saved_score": row["score"],
        "input_timeouts": render["input_timeouts"], "relaunches": cadence["relaunches"],
        "full_clock_problems": coverage["problems"],
    }


def compare(root, arch):
    release = read(BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json")
    pins = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")
    stage = read(root / "stage/stage.json")
    if (stage["notebook"], stage["source"], stage["sdk_commit"], stage["verified_files"]) != (
        release["notebook"], release["source"], pins["commit"], len(pins["files"])
    ):
        raise ValueError("Unexpected public notebook or organizer")
    receipts = root / "receipts"
    order = read(receipts / "order.json")
    if order != {"x86_64": ["stock", "mesa"], "aarch64": ["mesa", "stock"]}[arch]:
        raise ValueError("Run order differs from registration")
    machines, runs = {}, {}
    for profile in order:
        folder = receipts / profile
        machine = machines[profile] = read(folder / "machine.json")
        launch = read(folder / "launch.json")
        settings = {"GGA_GAMES": "blarglike"}
        if profile == "mesa":
            settings["EGL_PLATFORM"] = "surfaceless"
        if (launch["exit_code"] != 0 or launch["gateway_settings"] != settings or
                launch["participant_image"] != "sdcp-stock-practice" or machine["architecture"] != arch):
            raise ValueError(f"Unexpected {profile} launch")
        entry = read(folder / "participant/entry.json")
        if entry["notebook_sha256"] != stage["notebook"] or entry["agent_sha256"] != stage["agent"]:
            raise ValueError(f"Wrong player in {profile}")
        runs[profile] = game_result(folder)
    for field in ("architecture", "os", "kernel", "cpus", "cpu_max", "memory_max", "browser_sha256", "workflow_run"):
        if machines["stock"][field] != machines["mesa"][field]:
            raise ValueError(f"Unmatched {field} across renderer runs")
    stock, mesa = runs["stock"], runs["mesa"]
    if (stock["browser"], stock["seed"]) != (mesa["browser"], mesa["seed"]):
        raise ValueError("Browser version or public game seed changed")
    switch = ("swiftshader" in stock["renderer"].lower() and "llvmpipe" in mesa["renderer"].lower()
              and machines["mesa"]["egl_vendor_present"])
    gain = round(mesa["game_s"] - stock["game_s"], 2)
    wall_reduction = 100 * (stock["episode_wall_s"] - mesa["episode_wall_s"]) / stock["episode_wall_s"]
    both_finish = all(run["game_s"] == 600 and run["wall_capped_at_s"] is None for run in (stock, mesa))
    passed = (switch and mesa["clean"] and mesa["all_reached_pictures_drawn"] and mesa["delivered_99_percent_reached"]
              and (gain >= 60 or (both_finish and wall_reduction >= 10)))
    return {"arch": arch, "order": order, "stage": stage, "machines": machines, "runs": runs,
            "renderer_switched": switch, "game_seconds_gained": gain,
            "episode_wall_reduction_percent": round(wall_reduction, 2), "passed_gain_rule": passed}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="Directory containing the two original GitHub artifacts")
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    results = {}
    for arch in ("x86_64", "aarch64"):
        with TemporaryDirectory() as scratch:
            with ZipFile(args.directory / f"headless-maze-{arch}.zip") as archive:
                archive.extractall(scratch)
            results[arch] = compare(Path(scratch), arch)
            with ZipFile(args.directory / f"headless-probe-{arch}.zip") as archive:
                probe = json.loads(archive.read("probe.json"))
            results[arch]["renderer_probe"] = check_probe(probe, results[arch])
    if args.check and results != read(args.check):
        raise ValueError("The original stock game artifacts differ from the published results")
    print(json.dumps(results, indent=2, allow_nan=False))
