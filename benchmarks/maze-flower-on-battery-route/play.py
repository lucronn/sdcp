"""Play the frozen notebook through the regular practice function and keep a few original pictures."""
import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def episode(project, kit, book, output, day, entry):
    sys.path.insert(0, str(project))
    import practice_notebook as practice

    with gzip.open(HERE.parent / entry["reference"] / "run.json.gz") as f:
        rows = {r["frame"]: r for r in json.load(f)["turns"]}
    ordinary = practice.Observations

    class Pictures(ordinary):
        first_change = None

        def record(self, log, packet, reply, elapsed_ms):
            super().record(log, packet, reply, elapsed_ms)
            frame = packet["frame"]
            reference = rows.get(frame)
            if reference and self.first_change is None and (
                (reference["tool"], reference["params"]) != (reply.get("tool"), reply.get("params") or {})
                or reference["image_sha256"] != sha256(packet["image"]).hexdigest()
            ):
                self.first_change = frame
            if frame in entry["keep_frames"] or self.first_change is not None and 0 <= frame - self.first_change <= 8:
                folder = self.folder / "comparison"
                folder.mkdir(exist_ok=True)
                (folder / f"{frame}.jpg").write_bytes(packet["image"])

    practice.Observations = Pictures
    settings = argparse.Namespace(notebook=book, output=output, official=kit, games="blarglike",
        minutes=10, practice_date=practice.practice_day(day), profile_decisions=False,
        reuse_tool_catalog=True, hash_frames=True, cave_digs=False, maze_motion=True)
    with practice.official_dataset(kit) as data:
        practice.practice(settings, data)


def play(project, kit, book, root):
    spec = json.loads((HERE / "protocol.json").read_bytes())
    assert sha256(book.read_bytes()).hexdigest() == spec["candidate"]
    root.mkdir()
    for entry in spec["games"]:
        day = entry["date"]
        start = time.monotonic_ns()
        with (root / (day + ".log")).open("x") as log:
            run = subprocess.run([sys.executable, __file__, str(project), str(kit), str(book),
                                  str(root / day), day], stdout=log, stderr=subprocess.STDOUT, check=False)
        job = dict(role="trial", date=day, notebook=spec["candidate"], start_ns=start,
                   end_ns=time.monotonic_ns(), exit=run.returncode)
        (root / (day + ".job.json")).write_text(json.dumps(job, indent=2) + "\n")
        print(day, run.returncode, flush=True)
        run.check_returncode()


if __name__ == "__main__":
    paths = [Path(s).resolve() for s in sys.argv[1:5]]
    if len(sys.argv) == 5:
        play(*paths)
    else:
        day = sys.argv[5]
        spec = json.loads((HERE / "protocol.json").read_bytes())
        entry = next(g for g in spec["games"] if g["date"] == day)
        episode(*paths, day, entry)
