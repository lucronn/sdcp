"""Keep original observations at the equal-flower fork and the following two floors."""

from collections import deque
from datetime import date
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace


def main():
    project, official, book, output = (Path(s).resolve() for s in sys.argv[1:5])
    day = date.fromisoformat(sys.argv[5])
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook as practice

    if day == date(2026, 7, 23):
        original = practice.Observations.record
        before = deque(maxlen=3)
        previous_floor = None
        deadline = -1
        photos = output / "crossing"

        def save(image):
            path = photos / (sha256(image).hexdigest() + ".jpg")
            if not path.exists():
                photos.mkdir(exist_ok=True)
                path.write_bytes(image)

        def retain(observer, log, packet, reply, elapsed_ms):
            nonlocal deadline, previous_floor
            original(observer, log, packet, reply, elapsed_ms)
            frame, jpeg = packet["frame"], packet["image"]
            sample = observer.maze_motion.last
            floor = sample.floor if sample is not None else None
            if floor in (50, 51, 52, 53) and floor != previous_floor:
                for image in before:
                    save(image)
                deadline = max(deadline, frame + 12)
            if floor in (50, 51, 52) or frame <= deadline or abs(frame - 7336) <= 12:
                save(jpeg)
            if floor is not None:
                previous_floor = floor
            before.append(jpeg)

        practice.Observations.record = retain

    practice.practice(
        SimpleNamespace(
            notebook=book,
            output=output,
            games="blarglike",
            minutes=10,
            practice_date=day,
            hash_frames=True,
            maze_motion=True,
            reuse_tool_catalog=True,
        ),
        official,
    )


if __name__ == "__main__":
    main()
