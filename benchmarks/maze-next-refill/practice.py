"""Retain original July pictures around the two registered junctions during normal practice."""

from collections import deque
from datetime import date
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def reference_states(reference):
    with gzip.open(reference) as stream:
        game = json.load(stream)
    ids = json.loads(Path(__file__).with_name("identity.json").read_bytes())
    assert game["served"] == game["practice"]["notebook_sha256"] == ids["selected"]
    assert game["practice"]["practice_date"] == "2026-07-23"
    wanted = {}
    for row in game["turns"]:
        if row["frame"] in (8936, 11176):
            hud = row["hud"]
            wanted[
                (row["maze_tiles"], hud["floor"], hud["nutrients"], hud["battery"])
            ] = row["frame"]
    assert len(wanted) == 2
    return wanted


class CrossingPictures:
    def __init__(self, output, wanted):
        self.folder = output / "crossing"
        self.wanted = wanted
        self.centers = tuple(wanted.values())
        self.recent = deque(maxlen=2)
        self.through = -1
        self.previous_floor = None
        self.previous_match = None

    def save(self, data):
        self.folder.mkdir(exist_ok=True)
        dest = self.folder / (sha256(data).hexdigest() + ".jpg")
        if not dest.exists():
            dest.write_bytes(data)

    def observe(self, frame, image, sample):
        floor = sample.floor if sample is not None else None
        key = (
            None
            if sample is None
            else (sample.cells, floor, sample.food, sample.charge)
        )
        match = self.wanted.get(key)
        junction = match is not None and match != self.previous_match
        entering = floor in (8, 9, 10) and floor != self.previous_floor
        peak_floor = floor == 49 and floor != self.previous_floor
        if junction or entering or peak_floor:
            for earlier in self.recent:
                self.save(earlier)
            span = 400 if junction else 100 if peak_floor else 8
            self.through = max(self.through, frame + span)
        if frame <= self.through or any(abs(frame - f) <= 16 for f in self.centers):
            self.save(image)
        self.recent.append(image)
        if floor is not None:
            self.previous_floor = floor
        self.previous_match = match


def main():
    project, official, book, output, reference = (
        Path(p).resolve() for p in sys.argv[1:6]
    )
    day = date.fromisoformat(sys.argv[6])
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook as practice

    if day.isoformat() == "2026-07-23":
        pictures = CrossingPictures(output, reference_states(reference))
        record = practice.Observations.record

        def retain(observer, log, packet, reply, elapsed_ms):
            record(observer, log, packet, reply, elapsed_ms)
            pictures.observe(
                packet["frame"], packet["image"], observer.maze_motion.last
            )

        practice.Observations.record = retain
    args = SimpleNamespace(
        notebook=book,
        output=output,
        games="blarglike",
        minutes=10,
        practice_date=day,
        hash_frames=True,
        maze_motion=True,
        reuse_tool_catalog=True,
    )
    practice.practice(args, official)


if __name__ == "__main__":
    main()
