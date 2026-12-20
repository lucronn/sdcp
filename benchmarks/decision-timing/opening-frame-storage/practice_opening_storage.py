"""Share immutable opening JPEGs after the organizer has finished playing."""

import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory


LINK_UNAVAILABLE = {
    errno.EACCES, errno.EMLINK, errno.ENOSYS, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EPERM, errno.EXDEV,
}


def allocated_bytes(paths):
    blocks = {}
    for path in paths:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Opening frame is not a regular file: {path.name}")
        blocks[info.st_dev, info.st_ino] = info.st_blocks
    return sum(blocks.values()) * 512


def share_opening(folder):
    """Replace exact copies atomically, keeping each frame's ordinary filename."""
    frames = sorted(path for path in folder.iterdir() if re.fullmatch(r"[0-9]{5,}\.jpg", path.name))
    expected = {}
    with (folder.parent / "turns.jsonl").open(encoding="utf-8") as log:
        for line in log:
            row = json.loads(line)
            if row["seconds"] <= 12:
                expected[f"{int(row['frame']):05d}.jpg"] = row["image_sha256"]
    if set(expected) != {frame.name for frame in frames}:
        raise ValueError("Opening frame names differ from the recorded decisions")
    before = allocated_bytes(frames)
    seen = {}
    logical = linked = unavailable = 0
    with TemporaryDirectory(prefix=".opening-links-", dir=folder) as temporary:
        prepared = Path(temporary) / "next.jpg"
        for frame in frames:
            data = frame.read_bytes()
            logical += len(data)
            digest = hashlib.sha256(data).hexdigest()
            if digest != expected[frame.name]:
                raise ValueError(f"Opening JPEG differs from its delivered hash: {frame.name}")
            key = len(data), digest
            first = seen.setdefault(key, frame)
            if first == frame or first.samefile(frame) or first.read_bytes() != data:
                continue
            try:
                os.link(first, prepared)
            except OSError as error:
                if error.errno not in LINK_UNAVAILABLE:
                    raise
                unavailable += 1
                continue
            os.replace(prepared, frame)
            linked += 1
    return dict(frames=len(frames), logical_jpeg_bytes=logical, linked=linked,
                link_unavailable=unavailable, allocated_before=before,
                allocated_after=allocated_bytes(frames))


def opening_storage(first_attempt, final_attempt):
    attempts = {"first": share_opening(first_attempt / "opening")}
    if final_attempt != first_attempt:
        attempts["retry"] = share_opening(final_attempt / "opening")
    return attempts
