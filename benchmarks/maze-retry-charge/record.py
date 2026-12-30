"""Record the same indexed JPEG stream with one compression job in flight."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys


PLAY = "d3bce5cd86f093bc12bf791d50c8f8a3b7ce480c8f9cedba1fff6a9c1c4fee61"


class Recorder:
    def __init__(self, worker, stream):
        self.worker = worker
        self.stream = stream
        self.pending = deque()

    def write(self, jpeg):
        # Include the active write in the bound. Never drop a picture.
        while self.pending and (len(self.pending) >= 4 or self.pending[0].done()):
            self.pending.popleft().result()
        self.pending.append(self.worker.submit(self.stream.write, bytes(jpeg)))
        return len(jpeg)

    def drain(self):
        while self.pending:
            self.pending.popleft().result()


@contextmanager
def background_writer(path):
    from camera_seek import indexed_writer

    with indexed_writer(path) as stream, ThreadPoolExecutor(max_workers=1) as worker:
        recorder = Recorder(worker, stream)
        try:
            yield recorder
        finally:
            recorder.drain()


if __name__ == "__main__":
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode) or len(sys.argv) < 2:
        raise SystemExit("Run python -I -B record.py BENCH ... with the maze-return-stairs/play.py arguments")
    bench = Path(sys.argv[1]).resolve()
    script = bench / "maze-return-stairs/play.py"
    assert sha256(script.read_bytes()).hexdigest() == PLAY
    sys.path.insert(0, str(bench / "maze-flower-approach/shared-arrow/ten-minutes"))
    import camera_stream

    camera_stream.writer = background_writer
    run_path(str(script), run_name="__main__")
