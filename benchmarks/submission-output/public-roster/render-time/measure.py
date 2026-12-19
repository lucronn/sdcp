"""Time the organizer's pictured frames while the ordinary practice notebook plays the maze."""

import argparse
from contextvars import ContextVar
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import runpy
import sys
from time import monotonic_ns
from unittest.mock import patch


def measure(project, official, notebook, output):
    sys.path[:0] = [str(official), str(project)]
    from gga.browser import GameBrowser

    active = ContextVar("pictured_frame", default=None)
    rows = []
    original = GameBrowser._run_pictured_frame

    async def frame(browser):
        row = {"start_ns": monotonic_ns(), "before": browser.episode_frame}
        token = active.set(row)
        try:
            return await original(browser)
        finally:
            row.update(end_ns=monotonic_ns(), after=browser.episode_frame)
            rows.append(row)
            active.reset(token)

    def timed(method, name):
        async def call(browser, *args, **kwargs):
            row = active.get()
            if row is None:
                return await method(browser, *args, **kwargs)
            start = monotonic_ns()
            try:
                return await method(browser, *args, **kwargs)
            finally:
                row.setdefault(name, []).append([start, monotonic_ns()])
        return call

    runner = project / "practice_notebook.py"
    args = [str(runner), str(notebook), str(output), "--official", str(official),
            "--games", "blarglike", "--minutes", "0.5", "--profile-decisions", "--hash-frames"]
    owner = Path("/proc/stat")
    metadata = dict(
        kernel=platform.release(), affinity=sorted(os.sched_getaffinity(0)),
        notebook=sha256(notebook.read_bytes()).hexdigest(),
        driver=sha256(Path(__file__).read_bytes()).hexdigest(),
        runner=sha256(runner.read_bytes()).hexdigest(),
        sdk={p: sha256((official / p).read_bytes()).hexdigest()
             for p in ("gga/browser.py", "gga/game.py", "gga/lockstep.py", "games.json", "assets.sha256")},
        cpu_ticks_start=owner.read_text().splitlines()[0],
    )
    saved = sys.argv
    try:
        sys.argv = args
        with (
            patch.object(GameBrowser, "_run_pictured_frame", frame),
            patch.object(GameBrowser, "_frame_eval", timed(GameBrowser._frame_eval, "tick")),
            patch.object(GameBrowser, "_shots_after", timed(GameBrowser._shots_after, "picture")),
        ):
            runpy.run_path(str(runner), run_name="__main__")
    finally:
        sys.argv = saved
        metadata["cpu_ticks_end"] = owner.read_text().splitlines()[0]
        if output.is_dir():
            (output / "browser-clock.json").write_text(json.dumps(dict(metadata=metadata, frames=rows)) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "notebook", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    measure(**vars(parser.parse_args()))
