"""Replay archived game decisions on a fresh native host and compare the full route."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from ubuntu_maze import FULL_COURSES, HERE, prepare


def restore(root, player, course):
    archive = root / "maze-cameras.tar.zst"
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    with subprocess.Popen(["zstd", "-dc", archive], stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode="r|") as bundle:
            bundle.extractall(root, filter="data")
        if process.wait():
            raise ValueError("Failed to decompress the archived camera")
    source, _, notebook = prepare(root, player)
    cameras = root / "cameras"
    host = json.loads((cameras / "host.json").read_bytes())
    assert host["system"] == "Linux" and host["notebook"] == hashlib.sha256(notebook.read_bytes()).hexdigest()
    replay = subprocess.check_output([sys.executable, HERE / "survey_route.py", source, notebook, cameras / course])
    original = json.loads((cameras / f"{course}-route.json").read_bytes())
    assert json.loads(replay) == original, "The restored route differs from the native game"
    record = {"archive_sha256": digest, "notebook": host["notebook"], "course": course,
              "matching_decisions": original["matching_decisions"], "all_route_fields_equal": True,
              "route_sha256": hashlib.sha256(replay).hexdigest()}
    (root / "verified-route.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("player")
    cli.add_argument("course", choices=FULL_COURSES)
    args = cli.parse_args()
    restore(args.root.resolve(), args.player, args.course)
