"""Optional same-process recording for a 30-second organizer maze."""

import gc
import json
from math import isfinite
import mmap
import struct
from threading import get_native_id
from time import perf_counter_ns, thread_time_ns

FRAMES = range(4, 600, 4)
MARKS = (
    "server_enter",
    "observation_start",
    "observation_done",
    "agent_start",
    "agent_done",
    "server_return",
)
FIELDS = frozenset(("frame", "seconds", *MARKS))
WORD = struct.Struct("<I")
CLOCK_ROW = struct.Struct("<d12Q")
COST = struct.Struct("<7Q")  # native thread id, then three wall/thread pairs
COLLECTION = struct.Struct("<QIBB")  # monotonic ns, native tid, generation, starting
GC_LIMIT = 8192


def mapped(path, size):
    with path.open("xb+") as file:
        file.truncate(size)
        return mmap.mmap(file.fileno(), size)


class Slots:
    """A nonzero file header invalidates the trace. Each frame marker is committed last."""

    def __init__(self, path, layout):
        self.layout = layout
        self.stride = layout.size + WORD.size
        self.raw = mapped(path, WORD.size + self.stride * len(FRAMES))

    def invalid(self):
        WORD.pack_into(self.raw, 0, 1)

    def store(self, frame, fields):
        if type(frame) is not int or frame not in FRAMES:
            self.invalid()
            return
        offset = WORD.size + FRAMES.index(frame) * self.stride
        marker = offset + self.layout.size
        if WORD.unpack_from(self.raw, marker)[0]:
            self.invalid()
            return
        try:
            self.layout.pack_into(self.raw, offset, *fields)
        except (struct.error, TypeError, OverflowError):
            self.invalid()
        else:
            WORD.pack_into(self.raw, marker, frame)


def read_slots(raw, layout):
    stride = layout.size + WORD.size
    if len(raw) != WORD.size + stride * len(FRAMES) or WORD.unpack_from(raw)[0]:
        raise ValueError("Invalid trace header or length")
    rows = {}
    for i, frame in enumerate(FRAMES):
        offset = WORD.size + i * stride
        marker = WORD.unpack_from(raw, offset + layout.size)[0]
        if not marker:
            if any(raw[offset : offset + layout.size]):
                raise ValueError("Incomplete trace slot")
            continue
        if marker != frame:
            raise ValueError("Wrong frame in slot")
        rows[frame] = layout.unpack_from(raw, offset)
    return rows


class FixedJournal:
    def __init__(self, path):
        self.slots = Slots(path, CLOCK_ROW)

    def prepare(self, row):
        if row.keys() != FIELDS or any(
            not isinstance(row[key], (tuple, list)) or len(row[key]) != 2 for key in MARKS
        ):
            self.slots.invalid()
            return None
        try:
            return (
                row["seconds"],
                *row["server_enter"],
                *row["observation_start"],
                *row["observation_done"],
                *row["agent_start"],
                *row["agent_done"],
                *row["server_return"],
            )
        except TypeError:
            self.slots.invalid()
            return None

    def store(self, frame, fields):
        if fields is not None:
            self.slots.store(frame, fields)


class TextJournal:
    def __init__(self, path):
        self.file = path.open("x", buffering=1)

    def prepare(self, row):
        return json.dumps(row, separators=(",", ":")) + "\n"

    def store(self, frame, line):
        self.file.write(line)


def restored(raw, expected):
    values = read_slots(raw, CLOCK_ROW)
    if not values or list(values) != list(expected):
        raise ValueError("Notebook frames do not match the recorded replies")
    rows = []
    for frame, (seconds, *pairs) in values.items():
        if not isfinite(seconds) or any(
            values != sorted(values) for values in (pairs[::2], pairs[1::2])
        ):
            raise ValueError("Nonmonotonic or invalid notebook clocks")
        row = {"frame": frame, "seconds": seconds}
        for i, name in enumerate(MARKS):
            row[name] = pairs[2 * i : 2 * i + 2]
        rows.append(row)
    return rows


def writer(folder, mode):
    if mode == "fixed":
        journal = FixedJournal(folder / "notebook.bin")
    elif mode == "text":
        journal = TextJournal(folder / "notebook.jsonl")
    else:
        raise ValueError(mode)
    costs = Slots(folder / "writes.bin", COST)

    def record(row):
        start, cpu0 = perf_counter_ns(), thread_time_ns()
        fields = journal.prepare(row)
        middle, cpu1 = perf_counter_ns(), thread_time_ns()
        journal.store(row["frame"], fields)
        end, cpu2 = perf_counter_ns(), thread_time_ns()
        costs.store(row["frame"], (get_native_id(), start, cpu0, middle, cpu1, end, cpu2))

    return record


def observe_collections(folder):
    raw = mapped(folder / "collections.bin", WORD.size + GC_LIMIT * COLLECTION.size)
    count = 0

    def event(phase, info):
        nonlocal count
        now = perf_counter_ns()
        if count < GC_LIMIT:
            COLLECTION.pack_into(
                raw,
                WORD.size + count * COLLECTION.size,
                now,
                get_native_id(),
                info["generation"],
                phase == "start",
            )
            count += 1
            WORD.pack_into(raw, 0, count)
        else:
            WORD.pack_into(raw, 0, GC_LIMIT + 1)

    gc.callbacks.append(event)


def expand(folder):
    import os
    from pathlib import Path
    from tempfile import TemporaryDirectory

    frames = [
        json.loads(line)["frame"] for line in (folder / "gateway.jsonl").read_bytes().splitlines()
    ]
    rows = restored((folder / "notebook.bin").read_bytes(), frames)
    data = "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows).encode()
    target = folder / "notebook.jsonl"
    with TemporaryDirectory(dir=folder) as temp:
        complete = Path(temp) / target.name
        complete.write_bytes(data)
        try:
            os.link(complete, target)
        except FileExistsError:
            if target.read_bytes() != data:
                raise ValueError("An inconsistent notebook trace already exists") from None
