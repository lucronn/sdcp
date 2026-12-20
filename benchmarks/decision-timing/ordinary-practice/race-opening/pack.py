"""Keep the regular organizer evidence, startup times and first delivered pictures."""

import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path
from runpy import run_path


def pack_series(work, dest, packer):
    pack = run_path(str(packer))["pack"]
    source = work / "measurements"
    dest.mkdir()
    jobs = {}
    for name in ("01-parent", "01-trial", "02-trial", "02-parent", "ordinary"):
        run = source / name
        job = json.loads((source / (name + ".json")).read_bytes())
        ready = json.loads((run / "notebook/listening.json").read_bytes())
        assert job["exit"] == 0 and ready["notebook_sha256"] == job["notebook"]
        pack(run, dest / (name + ".tar.xz"), timings=True)
        job["session"] = ready["profile_clock"]["session"]
        if name != "ordinary":
            picture = run / "opening/00004.jpg"
            digest = sha256(picture.read_bytes()).hexdigest()
            target = dest / (digest + ".jpg")
            if not target.exists():
                shutil.copyfile(picture, target)
            job["first_jpeg"] = digest
        jobs[name] = job
    (dest / "jobs.json").write_text(json.dumps(jobs, indent=2) + "\n")


if __name__ == "__main__":
    pack_series(*(Path(arg).resolve() for arg in sys.argv[1:]))
