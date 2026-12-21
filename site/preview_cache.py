"""Reuse the measured duration and preview JPEG of unchanged local recordings."""
import hashlib
import math
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory


def recipe():
    identity = hashlib.sha256()
    for path in (Path(__file__), Path(__file__).with_name("build.py")):
        identity.update(path.read_bytes())
    for tool in ("ffmpeg", "ffprobe"):
        identity.update(subprocess.check_output([tool, "-version"]))
    return identity.hexdigest()


def restore(entry, poster):
    try:
        data = entry.read_bytes()
    except FileNotFoundError:
        return None
    checksum, payload = data[:32], data[32:]
    if len(payload) < 12 or checksum != hashlib.sha256(entry.name.encode() + payload).digest():
        return None
    seconds, = struct.unpack("!d", payload[:8])
    jpeg = payload[8:]
    if not math.isfinite(seconds) or seconds <= 0 or not jpeg.startswith(b"\xff\xd8") or not jpeg.endswith(b"\xff\xd9"):
        return None
    poster.write_bytes(jpeg)
    return seconds


def save(entry, seconds, poster):
    payload = struct.pack("!d", seconds) + poster.read_bytes()
    checksum = hashlib.sha256(entry.name.encode() + payload).digest()
    with TemporaryDirectory(dir=entry.parent) as directory:
        staging = Path(directory) / "preview"
        staging.write_bytes(checksum + payload)
        staging.replace(entry)


if __name__ == "__main__":
    print(recipe())
