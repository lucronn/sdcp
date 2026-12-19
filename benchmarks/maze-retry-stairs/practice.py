"""Keep original public JPEGs around a registered staircase in an ordinary organizer practice."""

from datetime import date
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace


def main():
    project, official, book, output = [Path(p).resolve() for p in sys.argv[1:5]]
    day, seconds, center = sys.argv[5:]
    seconds, center = int(seconds), int(center)
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook as practice

    record = practice.Observations.record
    saved_starts = set()
    keep_through = -1
    offsets = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}

    def retain(observer, log, packet, reply, elapsed_ms):
        nonlocal keep_through
        record(observer, log, packet, reply, elapsed_ms)
        frame = packet["frame"]
        sample = observer.maze_motion.last
        key = (reply.get("params") or {}).get("key")
        if (
            seconds > 30
            and sample is not None
            and key in offsets
            and reply.get("tool") == "press_key"
        ):
            middle = sample.player + offsets[key]
            stairs = sample.cells.index(">")
            if (
                0 <= middle < len(sample.cells)
                and sample.cells[middle] == "."
                and abs(middle % 30 - sample.player % 30) <= 1
                and abs(stairs % 30 - middle % 30) + abs(stairs // 30 - middle // 30)
                == 1
            ):
                start = (sample.cells, sample.floor, sample.food, sample.charge)
                if start not in saved_starts and len(saved_starts) < 32:
                    saved_starts.add(start)
                    keep_through = frame + 24
        if abs(frame - center) > 100 and frame > keep_through:
            return
        pictures = output / "crossing"
        pictures.mkdir(exist_ok=True)
        data = packet["image"]
        path = pictures / (sha256(data).hexdigest() + ".jpg")
        if not path.exists():
            path.write_bytes(data)

    practice.Observations.record = retain
    args = SimpleNamespace(
        notebook=book,
        output=output,
        games="blarglike",
        minutes=seconds / 60,
        practice_date=date.fromisoformat(day),
        hash_frames=True,
        maze_motion=True,
        reuse_tool_catalog=True,
    )
    practice.practice(args, official)


if __name__ == "__main__":
    main()
