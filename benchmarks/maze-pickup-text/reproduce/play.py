"""Keep original, content-addressed public pictures during a normal dated practice game."""
from argparse import Namespace
from datetime import date
from hashlib import sha256
import os
from pathlib import Path
import sys


def play(project, official, notebook, output, day):
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook as practice
    os.environ.update(SDCP_TERRAIN_PROJECT=str(project), SDCP_TERRAIN_OFFICIAL=str(official))
    practice.__file__ = str(Path(__file__).with_name("serve_hook.py"))
    record = practice.Observations.record

    def original_picture(self, log, packet, reply, elapsed):
        record(self, log, packet, reply, elapsed)
        raw = packet["image"]
        dest = output / "pictures" / (sha256(raw).hexdigest() + ".jpg")
        dest.parent.mkdir(exist_ok=True)
        if not dest.exists():
            dest.write_bytes(raw)

    practice.Observations.record = original_picture
    args = Namespace(notebook=notebook, output=output, games="blarglike", minutes=2,
                     profile_decisions=True, hash_frames=True, maze_motion=True,
                     cave_digs=False, practice_date=date.fromisoformat(day))
    practice.practice(args, official)


if __name__ == "__main__":
    play(*[Path(arg).resolve() for arg in sys.argv[1:5]], sys.argv[5])
