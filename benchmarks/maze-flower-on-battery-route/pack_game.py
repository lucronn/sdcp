"""Pack a completed organizer game, including its unsummarized game and practice receipts."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def pack(raw, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as scratch:
        staged = Path(scratch) / target.name
        previous = HERE.parent / "maze-week-later"
        receipt = json.loads((raw / "practice.json").read_bytes())
        if receipt["wall_capped_s"] is None:
            subprocess.run(
                [sys.executable, str(previous / "pack.py"), str(raw), str(staged)],
                check=True,
            )
        else:
            job_file = raw.with_name(raw.name + ".job.json")
            job = json.loads(job_file.read_bytes())
            assert (
                job["exit"] != 0
                and 0 < receipt["wall_capped_s"] == receipt["game_s"] < 600
            )
            assert job["notebook"] == receipt["notebook_sha256"]
            assert (
                sha256((raw / "notebook/agent.py").read_bytes()).hexdigest()
                == receipt["source_sha256"]
            )
            sys.path.insert(0, str(previous))
            utilities = run_path(str(previous / "pack.py"))
            utilities["export"](raw, staged, include_crossings=False)
            opening = utilities["opening_walls"](raw)
            for frame, digest in zip(opening["frames"], opening["images"], strict=True):
                photo = (raw / "opening" / f"{frame:05d}.jpg").read_bytes()
                assert sha256(photo).hexdigest() == digest
                (staged / "pictures" / (digest + ".jpg")).write_bytes(photo)
            (staged / "opening.json").write_text(json.dumps(opening, indent=2) + "\n")
            (staged / "job.json").write_bytes(job_file.read_bytes())
            peak_photo = (raw / "best.jpg").read_bytes()
            peak_hash = sha256(peak_photo).hexdigest()
            (staged / "pictures" / (peak_hash + ".jpg")).write_bytes(peak_photo)
            (staged / "best.json").write_bytes((raw / "best.json").read_bytes())
        for name in ("practice.json", "gga_run_details.json"):
            (staged / (name + ".gz")).write_bytes(
                gzip.compress((raw / name).read_bytes(), mtime=0)
            )
        by_frame = {
            r["frame"]: r
            for r in map(json.loads, (raw / "turns.jsonl").read_bytes().splitlines())
        }
        named = {}
        for picture in sorted((raw / "comparison").glob("*.jpg")):
            frame = int(picture.stem)
            photo = picture.read_bytes()
            digest = sha256(photo).hexdigest()
            assert by_frame[frame]["image_sha256"] == digest
            (staged / "pictures" / (digest + ".jpg")).write_bytes(photo)
            named[frame] = digest
        (staged / "comparison.json").write_text(
            json.dumps(named, sort_keys=True, indent=2) + "\n"
        )
        if target.exists():

            def content(folder):
                return {
                    p.relative_to(folder): p.read_bytes()
                    for p in folder.rglob("*")
                    if p.is_file()
                }

            assert content(staged) == content(target)
        else:
            staged.rename(target)


if __name__ == "__main__":
    pack(*(Path(s).resolve() for s in sys.argv[1:]))
