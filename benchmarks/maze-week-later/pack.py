"""Retain the ordinary practice receipts and the original pictures used in each comparison."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory

from check import printed_date, read_picture

HERE = Path(__file__).resolve().parent
export = runpy.run_path(str(HERE.parent / "maze-retry-stairs/export.py"))["export"]


def opening_walls(raw):
    previous = None
    for image in sorted((raw / "opening").glob("*.jpg")):
        frame = int(image.stem)
        try:
            cells, hud = read_picture(image)
            day = printed_date(image)
        except (AssertionError, ValueError):
            previous = None
            continue
        if (hud["floor"], hud["nutrients"]) != (1, 1) or not 48 <= hud["battery"] <= 50:
            previous = None
            continue
        walls = "".join("#" if c == "#" else "." for c in cells)
        digest = sha256(image.read_bytes()).hexdigest()
        if previous is not None:
            old_frame, old_day, old_walls, old_digest = previous
            if old_frame + 4 == frame and old_walls == walls and old_day == day:
                return dict(columns=30, rows=20, grid_frames=4, walls=walls, pictured_date=day,
                            frames=[old_frame, frame], images=[old_digest, digest])
        previous = frame, day, walls, digest
    raise ValueError("No adjacent opening frames show the same dated first-floor walls")


def pack(raw, out):
    job_file = raw.with_name(raw.name + ".job.json")
    job = json.loads(job_file.read_bytes())
    receipt = json.loads((raw / "practice.json").read_bytes())
    listener = json.loads((raw / "notebook/listening.json").read_bytes())
    assert job["exit"] == 0 and job["notebook"] == listener["notebook_sha256"] == receipt["notebook_sha256"]
    assert sha256((raw / "notebook/agent.py").read_bytes()).hexdigest() == receipt["source_sha256"]
    assert receipt["practice_request_builder"] == "reuse-tool-catalog" and receipt["minutes"] == 10
    assert receipt["wall_capped_s"] is None and receipt["practice_date"] == job["date"]
    assert not out.exists()
    opening = opening_walls(raw)
    with TemporaryDirectory(dir=out.parent) as scratch:
        staging = Path(scratch) / out.name
        export(raw, staging, include_crossings=False)
        for frame, digest in zip(opening["frames"], opening["images"], strict=True):
            photo = (raw / "opening" / f"{frame:05d}.jpg").read_bytes()
            assert sha256(photo).hexdigest() == digest
            (staging / "pictures" / (digest + ".jpg")).write_bytes(photo)
        (staging / "opening.json").write_text(json.dumps(opening, indent=2) + "\n")
        shutil.copyfile(job_file, staging / "job.json")
        staging.rename(out)


if __name__ == "__main__":
    pack(*(Path(s).resolve() for s in sys.argv[1:]))
