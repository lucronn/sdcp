"""Sample host page residency for the immutable software file during the cached run."""

import argparse
import ctypes
import json
import mmap
import os
from pathlib import Path
import time


def sample(software, group, output):
    page = os.sysconf("SC_PAGE_SIZE")
    size = software.stat().st_size
    count = (size + page - 1) // page
    bits = (ctypes.c_ubyte * count)()
    mincore = ctypes.CDLL(None, use_errno=True).mincore
    mincore.argtypes = [
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_ubyte),
    ]
    mincore.restype = ctypes.c_int
    with (
        software.open("rb") as raw,
        mmap.mmap(raw.fileno(), 0, access=mmap.ACCESS_COPY) as mapped,
        output.open("x", buffering=1) as stream,
    ):
        # Create an addressable private mapping; do not read, warm or evict its pages.
        address = ctypes.addressof(ctypes.c_char.from_buffer(mapped))
        while True:
            try:
                stats = dict(
                    line.split()
                    for line in (group / "memory.stat").read_text().splitlines()
                )
            except FileNotFoundError:
                return
            if mincore(address, size, bits) != 0:
                err = ctypes.get_errno()
                raise OSError(err, os.strerror(err))
            row = dict(
                host_ns=time.monotonic_ns(),
                page_bytes=page,
                total_pages=count,
                resident_pages=sum(b & 1 for b in bits),
                software_bytes=size,
                unit_refault_file=int(stats["workingset_refault_file"]),
                unit_file_bytes=int(stats["file"]),
            )
            print(json.dumps(row, separators=(",", ":")), file=stream)
            if (output.parent / "worker-exit.txt").exists():
                return
            time.sleep(10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("software", "group", "output"):
        parser.add_argument(key, type=Path)
    sample(**vars(parser.parse_args()))
