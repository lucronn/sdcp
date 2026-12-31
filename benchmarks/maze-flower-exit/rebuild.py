"""Reproduce an interrupted camera byte for byte from the checked retry and prefix."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys
import subprocess


def reproduce(bench, first, recovered, output=None):
    sys.path.insert(0, str(bench / "maze-flower-approach/shared-arrow/ten-minutes"))
    from camera_seek import BLOCK_BYTES, CameraBlocks
    from camera_stream import frames
    tools = run_path(str(Path(__file__).with_name("recover.py")))
    digest, ledger = tools["digest"], tools["ledger"]
    report = tools["read"](recovered / "interrupted.json")
    raw = recovered / "decisions.zst"
    log = recovered / "turns.jsonl"
    assert digest(raw) == report["extracted"] and digest(log) == report["complete"]
    assert digest(first) == report["interrupted"]
    rows, truncated = ledger(log), ledger(first)
    tools["verify_prefix"](bench, truncated, rows)
    assert len(truncated) == report["first"] and len(rows) == report["retry"]

    class Sink:
        def __init__(self):
            self.state = sha256()

        def write(self, data):
            self.state.update(data)
            if output is not None:
                output.write(data)

    class BlockWriter(CameraBlocks):
        def flush(self):
            if self.pending:
                block = subprocess.run(["zstd", "-q", "-8", "-T1", "--long=26", "-c"],
                                       input=self.pending, stdout=subprocess.PIPE, check=True).stdout
                self.output.write(block)
                self.sizes.append((len(block), len(self.pending)))
                self.pending.clear()

    sink = Sink()
    blocks = BlockWriter(sink, BLOCK_BYTES)
    for i, (_, image) in enumerate(frames(raw, rows)):
        if i < len(truncated):
            blocks.write(image)
    for _, image in frames(raw, rows):
        blocks.write(image)
    blocks.finish()
    assert sink.state.hexdigest() == report["combined"]
    return report["combined"]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("bench", "first", "recovered"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    if args.output:
        with args.output.open("xb") as destination:
            print(reproduce(args.bench, args.first, args.recovered, destination))
    else:
        print(reproduce(args.bench, args.first, args.recovered))
