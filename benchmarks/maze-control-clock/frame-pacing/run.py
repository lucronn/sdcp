"""Run the stock player with and without Chrome's frame-rate limit on one native host."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from measure import BENCH, DRAW_STAGES, FLAG, GAMES, HERE, PINS, compare, launched_browser
from clock import read

SHORT_ORDER = (("stock", "A"), ("trial", "A"), ("trial", "B"), ("stock", "B"))


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def game_process(stage, raw, game, role, order, duration, flag=FLAG):
    kit = stage / "kit"
    os.environ.update(GGA_ROOT=str(kit), GGA_GAMES=game, GGA_MINUTES=str(duration / 60), GGA_HEADLESS="1")
    sys.path.insert(0, str(kit))
    from gga import browser
    from play import play

    if role == "trial":
        browser.CHROMIUM_ARGS = [*browser.CHROMIUM_ARGS, flag]
    play(stage / "source", kit, stage / "sdcp-contest.ipynb", raw / f"{game}-{role}-{order}",
         raw / "pictures", None, duration / 60, None, game=game, profile_rendering=True)


def play_round(stage, raw, game, role, order, duration, trial):
    name = f"{game}-{role}-{order}"
    log = raw / (name + ".log")
    env = dict(os.environ, DEBUG="pw:browser")
    env.pop("DISPLAY", None)
    print("Playing", name, flush=True)
    with log.open("w") as stream:
        process = subprocess.run([sys.executable, __file__, stage, raw, "--trial", trial, "--one", game, role, order,
                                  str(duration)], env=env, stdout=stream, stderr=subprocess.STDOUT)
    if process.returncode:
        print(log.read_text(errors="replace")[-2500:], flush=True)
        raise RuntimeError(f"{name} exited {process.returncode}")
    write(raw / name / "launch.json", launched_browser(log))
    result, = read(raw / name / "gga_run_details.json")["per_game_results"]
    print(name, result["render_stats"]["game_s"], result["render_stats"]["episode_wall_s"],
          result["picture_stats"], flush=True)


def study(stage, raw, verify=False, trial="frame-limit"):
    flag = DRAW_STAGES if trial == "draw-stages" else FLAG
    pins = read(HERE / "draw-stages/inputs.json") if trial == "draw-stages" else PINS
    staged = read(stage / "stage.json")
    if any(staged[k] != pins[k] for k in ("source", "notebook")):
        raise ValueError("Wrong staged release")
    if not verify:
        raw.mkdir(parents=True, exist_ok=False)
        write(raw / "machine.json", {"architecture": platform.machine(), "system": platform.platform(),
              "stage": staged, "github_run": os.environ.get("GITHUB_RUN_ID")})
    report = {"machine": read(raw / "machine.json"), "games": {}}
    if report["machine"]["stage"] != staged:
        raise ValueError("Recording came from a different staged release")
    seen = set()
    for game in GAMES:
        if not verify:
            for role, order in SHORT_ORDER:
                play_round(stage, raw, game, role, order, 30, trial)
        pairs = {order: compare(raw, stage / "source", game, order, 30, seen, flag=flag, pins=pins)
                 for order in ("A", "B")}
        print(game, {k: (v["wall_saving_pct"], v["checks"]) for k,v in pairs.items()}, flush=True)
        if all(pair["qualifies"] for pair in pairs.values()):
            if not verify:
                for role in ("stock", "trial"):
                    play_round(stage, raw, game, role, "long", 120, trial)
            pairs["long"] = compare(raw, stage / "source", game, "long", 120, seen, flag=flag, pins=pins)
        report["games"][game] = pairs
        if not verify:
            write(raw / "results.json", report)
    if seen != {p.stem for p in (raw / "pictures").glob("*.jpg")}:
        raise ValueError("Camera files differ from the delivered picture inventory")
    if verify and read(raw / "results.json") != report:
        raise ValueError("Independent check differs from native report")
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("raw", type=Path)
    cli.add_argument("--one", nargs=4, metavar=("GAME","ROLE","ORDER","SECONDS"))
    cli.add_argument("--verify", action="store_true")
    cli.add_argument("--trial", choices=("frame-limit", "draw-stages"), default="frame-limit")
    args = cli.parse_args()
    stage, raw = args.stage.resolve(), args.raw.resolve()
    if args.one:
        game, role, order, seconds = args.one
        game_process(stage, raw, game, role, order, int(seconds), DRAW_STAGES if args.trial == "draw-stages" else FLAG)
    else:
        study(stage, raw, args.verify, args.trial)
