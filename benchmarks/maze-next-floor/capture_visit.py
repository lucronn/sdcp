"""Keep original participant pictures from the first pictured floor-five visit."""

import argparse
import sys
from datetime import date
from pathlib import Path

FRAMES = (808, 816, 824, 832, 840, 848, 856, 864)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "official", "notebook", "output"):
        parser.add_argument(name, type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    sys.path[:0] = [str(args.project), str(args.official)]
    import practice_notebook as practice

    original = practice.Observations.record

    def retain(observer, log, packet, reply, elapsed):
        if packet["frame"] in FRAMES:
            (args.output / f"visit-{packet['frame']}.jpg").write_bytes(packet["image"])
        return original(observer, log, packet, reply, elapsed)

    practice.Observations.record = retain
    args.games = "blarglike"
    args.minutes = 65 / 60
    args.practice_date = date(2026, 4, 17)
    args.hash_frames = args.reuse_tool_catalog = args.maze_motion = True
    practice.practice(args, args.official)


if __name__ == "__main__":
    main()
