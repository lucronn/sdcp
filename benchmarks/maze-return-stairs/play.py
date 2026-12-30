"""Record the game camera and tool receipts on an explicitly selected sample board."""

from argparse import ArgumentParser, Namespace
from datetime import date
from hashlib import file_digest
import json
from pathlib import Path
import sys


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def play(args):
    files = {
        args.book: args.notebook,
        args.source / "practice_notebook.py": "9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8",
        args.source / "agent.py": "c61d1ad78f52f2a8c38bfecfcf26a5974e6307936c8df8572585d0d0a72e092a",
        args.kit / "games.json": "827e7180e5d774f64913bd7ff774780e4dbacdc776366da9b70768326aa5ec42",
        args.kit / "gga/game.py": "aa9cc269215df001d8c889c0b0d3f5249b01f6578c24002021697320734b1527",
        args.kit / "kaggle_evaluation/gga_gateway.py": "f55362d4164c4445eecc6cf94ae3224353985ec8c52b9bdd5722fb53e8d28134",
    }
    for path, expected in files.items():
        if digest(path) != expected:
            raise ValueError(f"wrong installation: {path.name}")
    cameras = args.bench / "maze-flower-approach/shared-arrow/ten-minutes"
    sys.path[:0] = [str(args.source), str(args.kit), str(cameras)]
    from camera_stream import writer, verify
    from practice_notebook import Observations, official_dataset, practice

    part = args.output.with_suffix(".zst.part")
    if args.output.exists() or part.exists():
        raise FileExistsError(args.output)
    options = Namespace(games="blarglike", minutes=args.seconds / 60, notebook=args.book,
                        output=args.output, practice_date=args.day, hash_frames=True,
                        maze_motion=True, reuse_tool_catalog=True, practice_seed_salt=args.salt)
    original = Observations.record
    with official_dataset(args.kit) as kit, writer(part) as stream:
        def record(self, log, packet, reply, elapsed_ms):
            original(self, log, packet, reply, elapsed_ms)
            stream.write(packet["image"])

        Observations.record = record
        try:
            practice(options, kit)
        finally:
            Observations.record = original
    saved = verify(part, args.output / "turns.jsonl")
    part.rename(args.output / "decisions.zst")
    (args.output / "camera.json").write_text(json.dumps(saved, indent=2) + "\n")
    print(saved)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("bench", "kit", "source", "book", "output"):
        parser.add_argument(field, type=lambda s: Path(s).resolve())
    parser.add_argument("notebook")
    parser.add_argument("--day", type=date.fromisoformat, required=True)
    parser.add_argument("--seconds", type=int, choices=(240, 600), required=True)
    parser.add_argument("--salt", default="selected-entry-dec23")
    play(parser.parse_args())
