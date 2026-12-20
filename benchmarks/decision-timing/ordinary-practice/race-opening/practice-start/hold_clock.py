"""Time the organizer's startup methods in an isolated ordinary-practice run."""

import atexit
import json
import time
from functools import wraps
from hashlib import sha256
from pathlib import Path


def instrument():
    from gga import browser

    cls = browser.GameBrowser
    spans = []
    target = browser.ls.frames(browser.LOAD_HOLD_S)
    destination = Path.cwd() / "browser-start-spans.json"
    data = {
        "organizer_browser": sha256(Path(browser.__file__).read_bytes()).hexdigest(),
        "clock": time.get_clock_info("perf_counter").implementation,
        "fps": browser.ls.FPS,
        "configured_hold_seconds": browser.LOAD_HOLD_S,
        "configured_hold_frames": target,
        "spans": spans,
    }

    def timed(method):
        original = getattr(cls, method)

        @wraps(original)
        async def observe(instance, *args, **kwargs):
            if method == "run_frames" and not instance._holding:
                return await original(instance, *args, **kwargs)
            span = {"method": method, "frame_before": instance.frame}
            if method == "run_frames":
                span["requested"] = args[0] if args else kwargs["n"]
            spans.append(span)
            span["enter_ns"] = time.perf_counter_ns()
            try:
                result = await original(instance, *args, **kwargs)
                span["ok"] = True
                return result
            finally:
                span["exit_ns"] = time.perf_counter_ns()
                span["frame_after"] = instance.frame

        return observe

    for method in ("start", "_launch", "_load", "run_frames"):
        setattr(cls, method, timed(method))

    def save():
        with destination.open("x") as output:
            json.dump(data, output, indent=2)
            output.write("\n")

    atexit.register(save)
