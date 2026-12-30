"""Replay camera capture on delivered pictures and verify ordered, identical bytes."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, sleep


def benchmark(bench, parent):
    sys.path.insert(0, str(bench / "maze-flower-approach/shared-arrow/ten-minutes"))
    from camera_stream import frames, writer
    from camera_seek import BLOCK_BYTES
    from contextlib import closing

    background = run_path(str(Path(__file__).with_name("record.py")))["background_writer"]
    with (parent / "turns.jsonl").open() as ledger:
        data = []
        nbytes = 0
        with closing(frames(parent / "decisions.zst", map(json.loads, ledger))) as pictures:
            for _, image in pictures:
                data.append(image)
                nbytes += len(image)
                if nbytes > 3 * BLOCK_BYTES:
                    break
    assert nbytes > 3 * BLOCK_BYTES
    result = dict(jpegs=len(data), jpeg_bytes=nbytes)
    with TemporaryDirectory() as temp:
        for name, create in (("inline", writer), ("background", background)):
            out = Path(temp) / name
            latencies = []
            start = perf_counter()
            with create(out) as stream:
                for frame in data:
                    tick = perf_counter()
                    stream.write(frame)
                    latencies.append((perf_counter() - tick) * 1000)
                    # Compressed playback for a quick stress test. Both writers get identical pacing.
                    sleep(.01)
            elapsed = perf_counter() - start
            packed = out.read_bytes()
            result[name] = dict(seconds=round(elapsed, 3), max_ms=round(max(latencies), 3),
                                over_200_ms=sum(t > 200 for t in latencies),
                                sha256=sha256(packed).hexdigest(), bytes=len(packed))
        assert (Path(temp) / "inline").read_bytes() == (Path(temp) / "background").read_bytes()
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("bench", type=Path)
    cli.add_argument("parent", type=Path)
    args = cli.parse_args()
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(benchmark(args.bench, args.parent), indent=2))
