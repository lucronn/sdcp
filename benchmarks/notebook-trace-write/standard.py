"""Observe the existing timing-log write in ordinary practice without the RPC tracer."""

from argparse import Namespace
from contextlib import contextmanager
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import struct
import sys
from threading import get_native_id
from time import perf_counter_ns, thread_time_ns

from journal import Slots

AGENT_WRITE = struct.Struct("<6Q32s")
NOTEBOOK = "b97c4859c12bda3a5866e28c88f2c07d55bf1e3e12b53c5bdaa8394cdd60f29b"


class TimedStream:
    def __init__(self, original, journal):
        self.original = original
        self.journal = journal

    def write(self, text):
        start, cpu0 = perf_counter_ns(), thread_time_ns()
        result = self.original.write(text)
        end, cpu1 = perf_counter_ns(), thread_time_ns()
        # Bind the cost after the original write has returned. The ordinary
        # gateway still reads the original, line-buffered text file.
        payload = text.encode("utf-8")
        frame = json.loads(payload)["frame"]
        self.journal.store(
            frame, (get_native_id(), start, cpu0, end, cpu1, len(payload), sha256(payload).digest())
        )
        return result


class TimedPath:
    def __init__(self, original, journal):
        self.original = original
        self.journal = journal

    @contextmanager
    def open(self, *args, **kwargs):
        with self.original.open(*args, **kwargs) as stream:
            yield TimedStream(stream, self.journal)


def serve():
    project = Path(os.environ["SDCP_OBSERVED_PRACTICE_PROJECT"])
    sys.path[:0] = [str(project), os.environ["SDCP_OBSERVED_PRACTICE_KIT"]]
    import practice_timing

    original = practice_timing.time_agent_calls
    journal = Slots(Path(os.environ["SDCP_AGENT_WRITE_CLOCKS"]), AGENT_WRITE)

    def measured(server, path, *, session=None):
        if path.name != "agent-timings.jsonl":
            raise ValueError("Unexpected standard timing output")
        return original(server, TimedPath(path, journal), session=session)

    practice_timing.time_agent_calls = measured
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")


def play(project, kit, notebook, output):
    assert sha256(notebook.read_bytes()).hexdigest() == NOTEBOOK
    os.environ.update(
        SDCP_OBSERVED_PRACTICE_PROJECT=str(project),
        SDCP_OBSERVED_PRACTICE_KIT=str(kit),
        SDCP_AGENT_WRITE_CLOCKS=str(output.with_name(output.name + "-writes.bin")),
    )
    sys.path[:0] = [str(project), str(kit)]
    import practice_notebook

    practice_notebook.__file__ = __file__
    options = Namespace(
        notebook=notebook,
        output=output,
        games="blarglike",
        minutes=0.5,
        hash_frames=True,
        profile_decisions=True,
        cave_digs=False,
        maze_motion=False,
        practice_date=date(2026, 7, 23),
        reuse_tool_catalog=True,
    )
    practice_notebook.practice(options, kit)


if __name__ == "__main__":
    if sys.argv[1] == "--serve-reply-clocks":
        serve()
    else:
        play(*(Path(s).resolve() for s in sys.argv[1:]))
