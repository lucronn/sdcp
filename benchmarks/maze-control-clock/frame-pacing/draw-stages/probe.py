"""Time the existing Chromium screencast at its metadata stamp and Python event callback."""
from argparse import ArgumentParser
from contextlib import contextmanager
import gzip
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns, time_ns
from unittest.mock import patch


@contextmanager
def picture_events(browser_class, frames):
    receive = browser_class._on_frame
    wait = browser_class._shots_after
    arrivals = {}

    async def on_frame(browser, event):
        epoch, steady = time_ns(), perf_counter_ns()
        stamp = (event.get("metadata") or {}).get("timestamp")
        if stamp is not None and browser.pictured:
            key = (browser, round(float(stamp) * 1e6))
            arrivals.setdefault(key, []).append((epoch, steady))
        return await receive(browser, event)

    async def after(browser, stamp_ms, quiet, wait_s):
        if quiet:
            return await wait(browser, stamp_ms, quiet, wait_s)
        start_epoch, start = time_ns(), perf_counter_ns()
        fresh = await wait(browser, stamp_ms, quiet, wait_s)
        end, end_epoch = perf_counter_ns(), time_ns()
        # Associate the byte object returned by the organizer with its own stamped event.
        stamps = [round(ms * 1000) for ms, jpeg in browser._shots if fresh and jpeg is fresh[0]]
        received = arrivals.get((browser, stamps[0]), []) if len(stamps) == 1 else []
        frames.append(dict(frame=browser.episode_frame, tick_epoch_ms=stamp_ms, stamps_us=stamps,
                           arrivals=received.copy(), wait_start_epoch_ns=start_epoch, wait_start_ns=start,
                           wait_end_epoch_ns=end_epoch, wait_end_ns=end))
        return fresh

    with patch.object(browser_class, "_on_frame", on_frame), patch.object(browser_class, "_shots_after", after):
        yield


def run(stage, raw, game, launch_log=None):
    here = Path(__file__).resolve().parent
    os.environ.update(GGA_ROOT=str(stage / "kit"), GGA_GAMES=game, GGA_MINUTES="0.5", GGA_HEADLESS="1")
    sys.path[:0] = [str(stage / "kit"), str(here.parent.parent)]
    from gga.browser import GameBrowser
    from play import play, read

    pins = read(here / "inputs.json")
    staged = read(stage / "stage.json")
    if any(staged[k] != pins[k] for k in ("notebook", "source")):
        raise ValueError("Wrong staged contestant")
    if (raw / game).exists():
        raise FileExistsError(raw / game)
    frames = []
    with picture_events(GameBrowser, frames):
        play(stage / "source", stage / "kit", stage / "sdcp-contest.ipynb", raw / game,
             raw / "pictures", None, .5, None, game=game, profile_rendering=True)
    with gzip.open(raw / game / "screencast-events.jsonl.gz", "wt") as stream:
        for frame in frames:
            stream.write(json.dumps(frame, separators=(",", ":")) + "\n")
    if launch_log:
        sys.path.insert(0, str(here.parent))
        from measure import launched_browser
        (raw / game / "launch.json").write_text(json.dumps(launched_browser(launch_log), indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("raw", type=Path)
    cli.add_argument("game", choices=("blarglike", "asteroid_capitalist"))
    cli.add_argument("--launch-log", type=Path)
    args = cli.parse_args()
    run(args.stage.resolve(), args.raw.resolve(), args.game, args.launch_log)
