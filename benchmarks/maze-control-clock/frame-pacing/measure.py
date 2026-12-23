"""Compare original camera, control and browser receipts from matched practice runs."""
from hashlib import file_digest
import gzip
import json
from pathlib import Path
import re
import shlex
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from clock import arm, count_route_matches, pictured_scores, read

sys.path.insert(0, str(BENCH / "four-color-memory/repeated-views/stock-clock"))
from check_flight import photographed_cash

FLAG = "--disable-frame-rate-limit"
DRAW_STAGES = "--run-all-compositor-stages-before-draw"
GAMES = {"blarglike": pictured_scores, "asteroid_capitalist": photographed_cash}
PINS = read(BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json")


def launch_command(log):
    plain = re.sub(r"\x1b\[[0-9;]*m", "", log.read_text(errors="replace"))
    lines = [s.partition("<launching> ")[2] for s in plain.splitlines() if "<launching> " in s]
    if len(lines) != 1:
        raise ValueError(f"Expected one browser launch, found {len(lines)} in {log}")
    return shlex.split(lines[0])


def launched_browser(log):
    executable, *options = launch_command(log)
    with Path(executable).open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    return {"executable": executable, "sha256": digest, "options": options}


def common_options(launch, flag=FLAG):
    # Playwright creates a new temporary user-data directory for every game.
    return ["--user-data-dir=<fresh>" if s.startswith("--user-data-dir=") else s
            for s in launch["options"] if s != flag]


def frame_times(folder, game):
    paths = sorted((folder / "render-timings" / game).glob("attempt-*.jsonl.gz"))
    if len(paths) != 1:
        raise ValueError(f"Expected a single browser timing log in {folder}, found {len(paths)}")
    with gzip.open(paths[0], "rt") as file:
        rows = [json.loads(line) for line in file]
    complete = [r for r in rows if r["completed"] and r["after"] == r["before"] + 1 and r["before"] >= 0]
    intervals = [(a, b) for r in complete for field in ("tick", "picture") for a, b in r[field]]
    if any(a > b for a, b in intervals):
        raise ValueError("Browser timing intervals are out of order")
    def total(field):
        return sum(b - a for r in complete for a, b in r[field]) / 1e9
    return {"finished_frames": len(complete), "unfinished_calls": sum(not r["completed"] for r in rows),
            "game_tick_s": round(total("tick"), 4), "wait_for_picture_s": round(total("picture"), 4),
            "pictured_frame_s": round(sum(r["end_ns"] - r["start_ns"] for r in complete) / 1e9, 4)}


def compare(raw, source, game, order, duration, seen, *, flag=FLAG, pins=PINS):
    sys.path.insert(0, str(source))
    arms, traces, launches = {}, {}, {}
    names = [f"{game}-{role}-{order}" for role in ("stock", "trial")]
    for role, name in zip(("stock", "trial"), names):
        folder = raw / name
        result, rows, info = arm(folder, raw / "pictures", seen, duration, pins,
                                 game_id=game, score_reader=GAMES[game])
        assert info["date"] == "2026-07-23" and info["salt"] is None and info["role"] == "live"
        launches[role] = read(folder / "launch.json")
        launch = launches[role]
        if [launch["executable"], *launch["options"]] != launch_command(raw / (name + ".log")):
            raise ValueError(f"Stored launch differs from the original browser log for {name}")
        result["frame_timing"] = frame_times(folder, game)
        arms[role], traces[role] = result, rows
    a, b = arms["stock"], arms["trial"]
    left, right = launches["stock"], launches["trial"]
    matched = count_route_matches(traces["stock"], traces["trial"])
    turns = duration * 5 - 1
    tests = {
        "browser_binary": left["sha256"] == right["sha256"] and a["browser"] == b["browser"],
        "actual_flag": flag not in left["options"] and right["options"].count(flag) == 1,
        "other_flags": common_options(left, flag) == common_options(right, flag),
        "renderer": bool(a["renderer"]) and not a["renderer"].startswith("unknown") and a["renderer"] == b["renderer"],
        "seed": a["seed"] == b["seed"],
        "clean_delivery": a["clean"] and b["clean"],
        "drawn_frames": a["frames_drawn"] == b["frames_drawn"] == duration * 20,
        "pictures": matched["camera_frames"] == turns * 4,
        "controls": matched["controls"] == turns,
        "held_states": matched["held_states"] == turns,
        "pictured_result": bool(a["pictured_peak"]) and a["pictured_peak"] == b["pictured_peak"],
    }
    if flag == DRAW_STAGES:
        from details import compare_pictures, intervals

        camera = compare_pictures(raw, game, order)
        tests["applied_on_same_frame"] = (camera["shared_acknowledgments"] == turns - 1
                                          and camera["different_effect_frame"] == 0)
        for role in ("stock", "trial"):
            timing = intervals(raw / f"{game}-{role}-{order}", game)
            arms[role]["median_picture_wait_ms"] = timing.get("picture", {}).get("median_ms")
        waits = [arm_result["median_picture_wait_ms"] for arm_result in (a, b)]
        tests["ordinary_picture_faster"] = all(w is not None and w > 0 for w in waits) and waits[1] <= .9 * waits[0]
    gain = 1 - b["episode_wall_s"] / a["episode_wall_s"]
    return {"arms": arms, "matched": matched, "checks": tests, "wall_saving_pct": round(100 * gain, 2),
            "qualifies": all(tests.values()) and gain >= .10}
