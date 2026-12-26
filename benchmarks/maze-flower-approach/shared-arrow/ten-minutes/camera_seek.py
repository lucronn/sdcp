"""Independent groups of original JPEGs in a Zstandard seekable stream."""

import os
import struct
import subprocess
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from shutil import which
from tempfile import TemporaryFile

MAX_BLOCK = 32 * 1024 * 1024
BLOCK_BYTES = 16 * 1024 * 1024
MAX_JPEG = 8 * 1024 * 1024
TABLE_MAGIC = 0x184D2A5E
FOOTER_MAGIC = 0x8F92EAB1
PAIR = struct.Struct("<II")
FOOTER = struct.Struct("<IBI")


class CameraBlocks:
    def __init__(self, output, block_bytes):
        self.output = output
        self.limit = block_bytes
        self.pending = bytearray()
        self.sizes = []
        self.failed = False

    def write(self, jpeg):
        if not 0 < len(jpeg) <= MAX_JPEG:
            raise ValueError("Invalid decision picture size")
        if self.pending and len(self.pending) + len(jpeg) > self.limit:
            self.flush()
        self.pending.extend(jpeg)
        return len(jpeg)

    def flush(self):
        if not self.pending:
            return
        start = self.output.tell()
        try:
            subprocess.run(
                ["zstd", "-q", "-8", "-T1", "--long=26", "-c"],
                input=self.pending, stdout=self.output, check=True,
            )
        except BaseException:
            self.failed = True
            raise
        self.sizes.append((self.output.tell() - start, len(self.pending)))
        self.pending.clear()

    def finish(self):
        self.flush()
        if not self.sizes:
            raise ValueError("Empty decision camera")
        payload = b"".join(PAIR.pack(*pair) for pair in self.sizes)
        footer = FOOTER.pack(len(self.sizes), 0, FOOTER_MAGIC)
        self.output.write(PAIR.pack(TABLE_MAGIC, len(payload) + len(footer)) + payload + footer)


@contextmanager
def indexed_writer(path, *, block_bytes=BLOCK_BYTES):
    if not 0 < block_bytes <= MAX_BLOCK:
        raise ValueError("Invalid camera block size")
    with path.open("xb", buffering=0) as output:
        blocks = CameraBlocks(output, block_bytes)
        try:
            yield blocks
        except BaseException:
            # The organizer can stop early. Keep the pictures already delivered
            # so its existing recovery audit can reconcile them with the ledger.
            if (blocks.sizes or blocks.pending) and not blocks.failed:
                blocks.finish()
            raise
        else:
            blocks.finish()


def read_table(source):
    """Return compressed and original lengths, or None for an older recording."""
    total = source.seek(0, os.SEEK_END)
    if total < PAIR.size + FOOTER.size:
        return None
    source.seek(-FOOTER.size, os.SEEK_END)
    count, descriptor, magic = FOOTER.unpack(source.read(FOOTER.size))
    entry_size = 12 if descriptor & 0x80 else PAIR.size
    payload_size = count * entry_size + FOOTER.size
    start = total - PAIR.size - payload_size
    plausible = 0 < count <= 1_000_000 and start > 0
    if plausible:
        source.seek(start)
        header = PAIR.unpack(source.read(PAIR.size))
    if magic != FOOTER_MAGIC:
        if plausible and header == (TABLE_MAGIC, payload_size):
            raise ValueError("Damaged camera seek footer")
        return None
    if not plausible or descriptor & 0x7C or header != (TABLE_MAGIC, payload_size):
        raise ValueError("Invalid camera seek table")
    table = source.read(count * entry_size)
    record = struct.Struct("<II4x") if entry_size == 12 else PAIR
    sizes = list(record.iter_unpack(table))
    if sum(packed for packed, _ in sizes) != start or any(
        not (0 < packed <= 2 * MAX_BLOCK and 0 < raw <= MAX_BLOCK)
        for packed, raw in sizes
    ):
        raise ValueError("Camera block lengths disagree with the file")
    return sizes


def copy_exact(source, count, target=None):
    while count:
        data = source.read(min(count, 256 * 1024))
        if not data:
            raise ValueError("Short camera block")
        if target is not None:
            target.write(data)
        count -= len(data)


@lru_cache(maxsize=1)
def block_decoder():
    """Use the library supplied with zstd; the CLI remains sufficient on its own."""
    import ctypes
    if sys.platform == "darwin":
        executable = which("zstd")
        names = ["libzstd.dylib"]
        if executable:
            names.append(str(Path(executable).resolve().parents[1] / "lib/libzstd.dylib"))
    else:
        names = ["libzstd.so.1"] if os.name == "posix" else ["libzstd.dll"]
    for name in names:
        try:
            decode = ctypes.CDLL(name).ZSTD_decompress
        except (OSError, AttributeError):
            continue
        decode.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
        decode.restype = ctypes.c_size_t
        return decode
    return None


def read_range(source, table, start, size):
    """Decode just the containing block and consume its checksum before returning."""
    packed_start = raw_start = 0
    for packed, raw in table:
        if raw_start <= start < raw_start + raw:
            break
        packed_start += packed
        raw_start += raw
    else:
        raise ValueError("Decision outside camera index")
    prefix = start - raw_start
    if prefix + size > raw:
        raise ValueError("Decision crosses an indexed camera boundary")
    source.seek(packed_start)
    decode = block_decoder()
    if decode is not None:
        import ctypes
        compressed = source.read(packed)
        buffer = ctypes.create_string_buffer(raw)
        if len(compressed) != packed or decode(buffer, raw, compressed, packed) != raw:
            raise ValueError("Incomplete indexed camera block")
        return ctypes.string_at(ctypes.addressof(buffer) + prefix, size)
    # Constrain the ordinary zstd reader to exactly one compressed frame.
    # Neither corrupt dimensions nor data can grow the Python output buffer.
    with TemporaryFile() as bounded:
        copy_exact(source, packed, bounded)
        bounded.seek(0)
        with subprocess.Popen(
            ["zstd", "-qdc"], stdin=bounded, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        ) as decoder:
            with decoder.stdout as plain:
                copy_exact(plain, prefix)
                jpeg = plain.read(size)
                if len(jpeg) != size:
                    raise ValueError("Short decision picture")
                copy_exact(plain, raw - prefix - size)
                if plain.read(1):
                    raise ValueError("Extra bytes in indexed camera block")
            if decoder.wait():
                raise ValueError("Incomplete indexed camera block")
    return jpeg
