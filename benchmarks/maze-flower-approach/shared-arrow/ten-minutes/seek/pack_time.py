"""Time complete verified transcodes, including input reads and closing the encoder."""

from argparse import ArgumentParser
import gzip
import json
from pathlib import Path
import platform
from runpy import run_path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from camera_stream import frames
from camera_seek import indexed_writer


def pack(folder, original_script, work):
    previous = run_path(str(original_script))["writer"]
    with gzip.open(folder / "turns.jsonl.gz", "rt") as log:
        rows = list(map(json.loads, log))
    assert len(rows) == 1199
    samples = {"original": [], "seekable": []}
    sizes = {}

    def once(mode):
        sink = previous if mode == "original" else indexed_writer
        with TemporaryDirectory(dir=work) as tmp:
            output = Path(tmp) / "decisions.zst"
            start = perf_counter()
            with sink(output) as target:
                for _, raw in frames(folder / "decisions.zst", rows):
                    target.write(raw)
            elapsed = perf_counter() - start
            sizes[mode] = output.stat().st_size
            return elapsed

    for mode in samples:
        once(mode)
    for i in range(4):
        for mode in (("original","seekable") if i % 2 == 0 else ("seekable","original")):
            samples[mode].append(once(mode))
    return dict(host=platform.platform(), decisions=len(rows), ordered_pairs=4,
                wall_s=samples, median_s={k:median(v) for k,v in samples.items()}, sizes=sizes)


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("folder","previous_script","work","output"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    result=pack(a.folder,a.previous_script,a.work)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(result["median_s"])
