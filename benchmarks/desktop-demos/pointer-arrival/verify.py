"""Compare the archived pointer receipts with the original display recordings."""

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def button_frames(movie, line, frame_count):
    x, y, width, height = line
    assert height == 1
    crop = f"format=rgb24,crop={width}:1:{x}:{y}:exact=1"
    raw = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(movie), "-vf", crop,
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    )
    assert len(raw) == frame_count * width * 3
    empty, marked = [], []
    for frame in range(frame_count):
        start = frame * width * 3
        row = raw[start : start + width * 3]
        pixels = list(zip(row[::3], row[1::3], row[2::3], strict=True))
        if max(pixels[0]) < 10:  # Black console during startup or shutdown.
            continue
        assert all(abs(a - b) < 12 for a, b in zip(pixels[0], (38, 89, 165)))
        white = [i for i, rgb in enumerate(pixels) if min(rgb) > 175 and max(rgb) - min(rgb) < 40]
        assert white in ([], list(range(10, 18)))
        (marked if white else empty).append(frame)
    return empty, marked


def check(movie_name, film):
    movie = ROOT / movie_name
    assert hashlib.sha256(movie.read_bytes()).hexdigest() == film["sha256"]
    trace = json.loads((ROOT / film["receipt"]).read_bytes())
    assert trace["line"] == film["line"]
    assert trace["receipt"]["status"] == film["physical"]["status"]
    assert trace["receipt"] == trace["duplicate"] and not trace["repeats"]
    last_axis = max(i for i, event in enumerate(trace["writes"]) if event["event_type"] == 3)
    sync = trace["writes"][last_axis + 1]
    assert (sync["event_type"], sync["code"]) == (0, 0)
    end = sync["end_ns"]
    buttons = [(ns, value) for ns, dev, typ, code, value in trace["kernel"]
               if dev == "absolute" and (typ, code) == (1, 272)]
    assert len(buttons) == film["physical"]["physical_edges"]
    limit = buttons[0][0] + 1_000 if buttons else trace["receipt"]["end_ns"]
    points = [(s["frame"], s["ns"], s["xy"]) for s in trace["sampled"]]
    assert len(points) == film["physical"]["samples"]
    arrivals = [f["ns"] for f in trace["frames"] if f["run"] == trace["run"] and f["complete"]
                and end < f["ns"] <= limit and f["display"] == trace["display"]
                and (f["id"], f["ns"], f["xy"]) in points
                and all(abs(a - b) < 1 for a, b in zip(f["xy"], trace["point"], strict=True))]
    elapsed = round((min(arrivals) - end) / 1e6, 2) if arrivals else None
    assert elapsed == film["physical"]["axis_to_arrival_ms"]
    empty, marked = button_frames(movie, trace["line"], int(film["nb_frames"]))
    assert (empty, marked) == (film["empty_frames"], film["marked_frames"])
    if trace["case"] == "click":
        assert [value for _, value in buttons] == [1, 0]
        assert elapsed is not None and empty and marked and max(empty) < min(marked)
    else:
        assert trace["case"] == "masked-click" and not buttons and not marked and empty
        assert elapsed is None
    print(f"{movie.name}: {len(buttons)} button events, {len(marked)} marked frames, "
          f"{len(empty)} clear frames")


if __name__ == "__main__":
    films = json.loads((ROOT / "measurements.json").read_bytes())["button_films"]
    assert len(films) == 2
    for name, film in films.items():
        check(name, film)
