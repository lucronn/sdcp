"""Capture and independently audit a fresh organizer clock through the practice recorder."""

from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
STUDY = BENCH / "maze-reserves/visible-charge/last-point"
sys.path.insert(0, str(HERE.parent))
from camera_stream import frame_at
from camera_seek import indexed_writer, read_table


def play_clock(work, output, package, kit, *, ordinary=False):
    work.mkdir(parents=True)
    pins = json.loads((STUDY / "candidate.json").read_bytes())
    if package is None:
        package = work / "package"
        prepare = BENCH / "submission-output/public-roster/hosted-linux/prepare.py"
        run_path(str(prepare))["stage"](package, notebook_release=pins, keep_source_archive=True)
        run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](package)
        (package / "installed").symlink_to("source", target_is_directory=True)
        shutil.copyfile(STUDY / "package.json", package / "package.json")
        kit = package / "kit"
    folder = work / "clock"
    play = run_path(str(HERE.parent / "play.py"))["play"]
    camera = {} if ordinary else {"camera_writer": indexed_writer}
    play("trial", package, kit, folder, pins=pins, board_date=date(2035, 11, 12),
         seconds=30, **camera)
    audit_clock(work, output, package, kit)


def audit_clock(work, output, package, kit):
    pins = json.loads((STUDY / "candidate.json").read_bytes())
    folder = work / "clock"
    # The existing stock auditor reruns the selected notebook from every original image.
    public = BENCH / "maze-reserves/visible-charge"
    sys.path.insert(0, str(public))
    from mac_checks import check
    check(folder, package, kit, work / "audit", work / "score.json")
    score = json.loads((work / "score.json").read_bytes())
    assert score["matched"] == score["decisions"] == 149 and score["clean"] and score["complete"]
    with (folder / "turns.jsonl").open() as log:
        rows = list(map(json.loads, log))
    stream = folder / "decisions.zst"
    with stream.open("rb") as inp:
        blocks = read_table(inp)
    assert blocks and len(blocks) >= 2
    row, jpeg = frame_at(stream, iter(rows), rows[-1]["frame"])
    assert sha256(jpeg).hexdigest() == rows[-1]["image_sha256"]
    output.write_text(json.dumps(dict(score=score, blocks=blocks,
        camera=json.loads((folder / "camera.json").read_bytes()), last_frame=row["frame"],
        last_jpeg=row["image_sha256"], release=pins["release"]), indent=2)+"\n")
    print("Verified", score["matched"], "turns and extracted frame", row["frame"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--package", type=Path)
    cli.add_argument("--kit", type=Path)
    cli.add_argument("--audit-only", action="store_true", help="Recheck a clock already retained on disk")
    cli.add_argument("--ordinary", action="store_true", help="Use the default practice recorder")
    args=cli.parse_args()
    if args.audit_only:
        package = args.package or args.work / "package"
        audit_clock(args.work.resolve(), args.output.resolve(), package, args.kit or package / "kit")
    else:
        play_clock(args.work.resolve(), args.output.resolve(), args.package, args.kit, ordinary=args.ordinary)
