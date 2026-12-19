"""Publish local decision clocks in shared file pages before formatting their JSON."""

from contextlib import contextmanager
import json
import mmap
from pathlib import Path
from struct import Struct
from threading import Lock
from uuid import UUID


HEADER = Struct("<8s16s")
MAGIC = b"GGACLK01"
# Sequence numbers bracket frame, game time, start, end, thread CPU and success.
RECORD = Struct("<QQdQQQB7xQ")
EMPTY = bytes(RECORD.size)


def timing_event(frame, seconds, ok, started, ended, cpu_ns, session):
    event = dict(
        frame=frame,
        seconds=seconds,
        ok=ok,
        agent_wall_ns=ended - started,
        agent_thread_cpu_ns=cpu_ns,
    )
    if session is not None:
        event["agent_clock"] = dict(session=session, start_ns=started, end_ns=ended)
    return event


@contextmanager
def mapped_writer(path, session, *, slots=1024):
    if slots < 2:
        raise ValueError("A clock file needs space for an event and an empty slot")
    lock = Lock()
    used = 0
    capacity = slots
    with path.open("xb+") as stream:
        stream.write(HEADER.pack(MAGIC, UUID(session).bytes))
        stream.truncate(HEADER.size + capacity * RECORD.size)
        stream.flush()
        pages = mmap.mmap(stream.fileno(), 0)
        try:

            def record(frame, seconds, ok, started, ended, cpu_ns):
                nonlocal pages, capacity, used
                with lock:
                    # Keep one zero slot at the end even on an exact chunk boundary.
                    if used + 1 == capacity:
                        pages.close()
                        capacity += slots
                        stream.truncate(HEADER.size + capacity * RECORD.size)
                        pages = mmap.mmap(stream.fileno(), 0)
                    serial = used + 1
                    RECORD.pack_into(
                        pages,
                        HEADER.size + used * RECORD.size,
                        serial,
                        frame,
                        seconds,
                        started,
                        ended,
                        cpu_ns,
                        ok,
                        serial,
                    )
                    used += 1

            yield record
        finally:
            if not pages.closed:
                pages.close()


class MappedTimingReader:
    def __init__(self, stream, export, session):
        if stream.read(HEADER.size) != HEADER.pack(MAGIC, UUID(session).bytes):
            raise ValueError("Different clock file version or timing session")
        self.stream = stream
        self.export = export
        self.session = session
        self.consumed = 0

    def readline(self):
        # An empty slot can acquire an event when the next episode starts.
        self.stream.seek(HEADER.size + self.consumed * RECORD.size)
        data = self.stream.read(RECORD.size)
        if len(data) != RECORD.size:
            raise ValueError("Truncated mapped timing file")
        if data == EMPTY:
            return ""
        serial, frame, seconds, start, end, cpu, ok, commit = RECORD.unpack(data)
        if (
            serial != self.consumed + 1
            or commit != serial
            or end < start
            or ok not in (0, 1)
        ):
            raise ValueError("Invalid or uncommitted mapped timing event")
        event = timing_event(frame, seconds, bool(ok), start, end, cpu, self.session)
        line = json.dumps(event) + "\n"
        self.export.write(line)
        self.consumed += 1
        return line


@contextmanager
def mapped_events(folder: Path, session):
    with (folder / "agent-timings.bin").open("rb", buffering=0) as stream:
        with (folder / "agent-timings.jsonl").open(
            "x", encoding="utf-8", buffering=1
        ) as export:
            yield MappedTimingReader(stream, export, session)
