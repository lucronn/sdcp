"""Play a published notebook for ten minutes on the registered October maze."""

import json
import sys
import tarfile
from argparse import ArgumentParser, Namespace
from datetime import date
from hashlib import file_digest
from pathlib import Path

from camera_stream import verify, writer

HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as data:
        return file_digest(data, "sha256").hexdigest()


def play(role, package, kit, output, *, pins=None, board_date=date(2033, 10, 17), seconds=600,
         camera_writer=writer):
    if pins is None:
        pins = json.loads((HERE.parent / ("release.json" if role == "parent" else "package.json")).read_bytes())
    notebook = package / "sdcp-contest.ipynb"
    source = package / "practice-source.tar.gz"
    if digest(notebook) != pins["notebook"] or digest(source) != pins["source"]:
        raise ValueError("Unexpected published notebook or practice source")
    with tarfile.open(source) as archive:
        for name in ("practice_notebook.py", "agent.py"):
            if archive.extractfile(name).read() != (package / "installed" / name).read_bytes():
                raise ValueError(f"Installed {name} differs from release")
    sys.path[:0] = [str(package / "installed"), str(kit)]
    from practice_notebook import Observations, official_dataset, practice

    part = output.with_name(output.name + "-camera.zst.part")
    if output.exists():
        raise FileExistsError(output)
    record = Observations.record
    with official_dataset(kit) as official, camera_writer(part) as stream:
        def capture(self, log, packet, reply, elapsed_ms):
            record(self, log, packet, reply, elapsed_ms)
            stream.write(packet["image"])

        Observations.record = capture
        options = Namespace(
            games="blarglike", minutes=seconds / 60, notebook=notebook, output=output,
            practice_date=board_date, hash_frames=True, maze_motion=True, reuse_tool_catalog=True,
        )
        try:
            practice(options, official)
        finally:
            Observations.record = record
    saved = verify(part, output / "turns.jsonl")
    part.rename(output / "decisions.zst")
    (output / "camera.json").write_text(json.dumps(saved, indent=2) + "\n")
    print(role, saved, flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("trial", "parent"))
    for name in ("package", "kit", "output"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    args = parser.parse_args()
    play(args.role, args.package, args.kit, args.output)
