"""Retain the first divergence pictures from the observer side of an ordinary dated game."""

import argparse
import gzip
import json
import sys
from datetime import date
from hashlib import sha256
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "notebook", "output", "control"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    parser.add_argument("practice_date", type=date.fromisoformat)
    parser.add_argument("--seconds", type=int, default=600)
    args = parser.parse_args()
    with gzip.open(args.control) as f:
        expected = {t["frame"]: t for t in json.load(f)["turns"]}
    sys.path[:0] = [str(args.project), str(args.official)]
    import practice_notebook as practice

    original = practice.Observations.record
    first = last_floor = None
    floors_left = 2

    def observe(observer, log, packet, reply, elapsed_ms):
        nonlocal first, last_floor, floors_left
        original(observer, log, packet, reply, elapsed_ms)
        frame, jpeg = packet["frame"], packet["image"]
        save = False
        if first is None:
            reference = expected.get(frame)
            if (
                reference is None
                or reference["image_sha256"] != sha256(jpeg).hexdigest()
                or (reply.get("tool"), reply.get("params") or {})
                != (reference["tool"], reference["params"])
            ):
                first = frame
        if first is not None:
            save = 0 <= frame - first <= 2 * packet["grid_frames"]
        if observer.last_hud and observer.last_hud[1]["frame"] == frame:
            hud = observer.last_hud[1]
            floor = hud["floor"]
            if first is not None and last_floor is not None:
                if floor < last_floor or hud["battery"] == 0:
                    floors_left = 0
                if floor == last_floor + 1 and floors_left:
                    save = True
                    floors_left -= 1
            last_floor = floor
        if save:
            (args.output / f"divergence-{frame}.jpg").write_bytes(jpeg)

    practice.Observations.record = observe
    args.games = "blarglike"
    args.minutes = args.seconds / 60
    args.hash_frames = args.maze_motion = args.reuse_tool_catalog = True
    practice.practice(args, args.official)


if __name__ == "__main__":
    main()
