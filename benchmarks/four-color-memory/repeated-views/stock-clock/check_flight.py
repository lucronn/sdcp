"""Recompute both flight timing pairs from the published camera and organizer files."""
import argparse
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from capture_flight import HERE, ORDER, PLAYER, RECORDS, digest, read

sys.path.insert(0, str(PLAYER.parent))
from clock import arm, matched_route
from play import make_playback

sys.path.insert(0, str(PLAYER.parents[1] / "submission-output"))
from submission_output import participant_health


def jpeg_reader(log):
    readings = [line.removeprefix("Selected JPEG rows: ") for line in log.splitlines()
                if line.startswith("Selected JPEG rows: ")]
    return readings[0] if len(readings) == 1 and readings[0] in ("native", "Pillow fallback") else None


def photographed_cash(rows, pictures):
    from practice_hud import pictured_panel, read_panel

    previous = None
    last = {}
    for row in rows:
        hud = read_panel(pictured_panel((pictures / (row["image"]+".jpg")).read_bytes()))
        if previous and hud.get("cash") is not None and hud.get("ships") is not None:
            old_hud, old = previous
            if ((hud["cash"], hud["ships"]) == (old_hud.get("cash"), old_hud.get("ships"))
                    and row["frame"] == old["frame"] + 4):
                last = {"cash": hud["cash"], "ships": hud["ships"], "seconds": row["seconds"],
                        "pictures": [old["image"], row["image"]]}
        previous = hud, row
    return last


def timing_pair(live, recorded):
    route = matched_route(live, recorded, 30)
    a, b = live[0], recorded[0]
    route["pictured_result_matches"] = bool(a["pictured_peak"]) and a["pictured_peak"] == b["pictured_peak"]
    route["participants_clean"] = a["participant"]["clean"] and b["participant"]["clean"]
    route["same_jpeg_reader"] = bool(a["jpeg_reader"]) and a["jpeg_reader"] == b["jpeg_reader"]
    route["valid"] = (route["valid"] and route["pictured_result_matches"] and
                      route["participants_clean"] and route["same_jpeg_reader"] and
                      a["frames_drawn"] == b["frames_drawn"] == 600)
    if route["valid"]:
        route["callback_cpu_saved_pct"] = round(100 * (1-b["callback_cpu_ms"]/a["callback_cpu_ms"]), 3)
        route["real_seconds_saved"] = round(a["episode_wall_s"]-b["episode_wall_s"], 3)
        route["episode_time_saved_pct"] = round(100 * (1-b["episode_wall_s"]/a["episode_wall_s"]), 3)
        route["met_thresholds"] = (b["callback_cpu_ms"] <= a["callback_cpu_ms"] * .20
                                   and b["episode_wall_s"] <= a["episode_wall_s"] * .97)
    return route


def check(study, originals, book, package, scratch):
    manifest = read(study / "flight-finished.json")
    assert digest(originals) == manifest["archive"]
    selection = read(HERE.parent / "selection.json")
    assert digest(book) == selection["selected"] and digest(package) == selection["practice_source"]
    stock = study / "linux-originals.tar.gz"
    stock_sha = digest(stock)
    assert stock_sha == read(study / "finished.json")["archive"]
    with tarfile.open(stock) as tar:
        stage = json.load(tar.extractfile("stage.json"))
        episodes = json.load(tar.extractfile("proof-full/gateway/gga_run_details.json"))["per_game_results"]
        stock_reader = jpeg_reader(tar.extractfile("proof-full/participant/process.log").read().decode())
    flight, = [g for g in episodes if g["game_id"] == "asteroid_capitalist"]
    source = scratch / "source"
    with tarfile.open(package) as tar:
        tar.extractall(source, filter="data")
    sys.path.insert(0, str(source))
    root = scratch / "flights"
    with tarfile.open(originals) as tar:
        tar.extractall(root, filter="data")
    machine = read(root / "machine.json")
    assert machine["order"] == list(ORDER) and machine["stage"] == stage
    assert stage["architecture"] == "aarch64" and stage["cpus"] == 6
    assert machine["stock_archive"] == stock_sha and machine["source"] == digest(package)
    assert machine["play"] == digest(PLAYER) and machine["diagnostic_agent"] == digest(PLAYER.with_name("participant.py"))
    missing = {name: [part for part in RECORDS if not (root/name/part).is_file()] for name in ORDER}
    if manifest["exit_code"] or any(missing.values()):
        assert manifest["exit_code"] != 0
        return {"status":"incomplete", "missing":missing, "exit_code":manifest["exit_code"]}
    reference = root / "A-live/turns.json"
    diagnostic = scratch / "diagnostic.ipynb"
    make_playback(book, reference, scratch, diagnostic)
    identity = {"notebook": digest(book), "diagnostic": digest(diagnostic)}
    tape = digest(scratch / "maze-tape.json")
    pictures = root / "pictures"
    seen = set()
    runs = {}
    last_reply = 0
    for name in ORDER:
        folder = root / name
        measured = arm(folder, pictures, seen, 30, identity, game_id="asteroid_capitalist",
                       score_reader=photographed_cash)
        result, rows, meta = measured
        participant_log = folder / "participant.log"
        result["participant"] = participant_health(participant_log)
        result["jpeg_reader"] = jpeg_reader(participant_log.read_text(errors="replace"))
        assert result["seed"] == flight["seed"] and meta["date"] is None and meta["salt"] is None
        assert result["role"] == name.split("-")[1]
        assert result["browser"] == flight["render_stats"]["browser"]
        assert result["renderer"] == flight["render_stats"]["gl_renderer"]
        if rows:
            assert rows[0]["request_ns"] > last_reply
            last_reply = rows[-1]["reply_ns"]
        if result["role"] == "playback":
            assert meta["tape_sha256"] == tape
        runs[name] = measured
    assert {path.stem for path in pictures.glob("*.jpg")} == seen
    pairs = {key:timing_pair(runs[key+"-live"], runs[key+"-playback"]) for key in ("A","B")}
    return {"status":"complete", "archive":manifest["archive"], "stock_archive":stock_sha, "stock_jpeg_reader":stock_reader,
            "notebooks":identity, "tape":tape, "seed":flight["seed"], "unique_pictures":len(seen),
            "runs":{name:record[0] for name,record in runs.items()}, "pairs":pairs,
            "both_pairs_matched":all(pair["valid"] for pair in pairs.values()),
            "both_pairs_met_thresholds":all(pair.get("met_thresholds", False) for pair in pairs.values())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("originals","notebook","source_package"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--study", type=Path, default=HERE)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    with TemporaryDirectory() as temporary:
        result = check(args.study, args.originals, args.notebook, args.source_package, Path(temporary))
    target = args.study / "flight-results.json"
    if args.record:
        target.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    else:
        assert result == read(target)
    print(result["status"], result.get("pairs", result.get("missing")))
