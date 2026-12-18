"""Retain original pictures around an adjacent battery during ordinary organizer practice."""
from argparse import Namespace
from datetime import date
from hashlib import sha256
import os
from pathlib import Path
import sys


def play(project, official, notebook, output, day):
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook as practice
    os.environ.update(SDCP_MAZE_PRACTICE_PROJECT=str(project), SDCP_MAZE_OFFICIAL=str(official))
    practice.__file__ = str(Path(__file__).with_name("serve_choices.py"))
    original = practice.Observations.record

    def record(self, log, packet, reply, elapsed):
        original(self, log, packet, reply, elapsed)
        sample = self.maze_motion.last if self.maze_motion is not None else None
        if sample is not None and sample.charge <= 44:
            i = sample.player
            nearby = [j for j in (i-30, i+30, i-1, i+1) if 0 <= j < 600 and abs(i%30-j%30) <= 1]
            if any(sample.cells[j] == "b" for j in nearby) and reply.get("tool") == "press_key":
                self.collect_through = packet["frame"] + 24
        if packet["frame"] <= getattr(self, "collect_through", -1):
            raw = packet["image"]
            target = self.folder / "pickup-pictures" / (sha256(raw).hexdigest() + ".jpg")
            target.parent.mkdir(exist_ok=True)
            if not target.exists():
                target.write_bytes(raw)

    practice.Observations.record = record
    args = Namespace(notebook=notebook, output=output, games="blarglike", minutes=2,
                     profile_decisions=True, hash_frames=True, maze_motion=True, cave_digs=False,
                     practice_date=date.fromisoformat(day))
    practice.practice(args, official)


if __name__ == "__main__":
    play(*[Path(v).resolve() for v in sys.argv[1:5]], sys.argv[5])
