"""Second reading of bounded menu print using SDCP's local English worker."""
import atexit
from functools import lru_cache
import re

from PIL import Image
from ocr_client import LocalOCR, ReadError, recognize, transcription


@lru_cache(maxsize=1)
def worker():
    reader = LocalOCR()
    atexit.register(reader.close)
    return reader


@lru_cache(maxsize=32)
def stable_text(size, pixels):
    reader = worker()
    if reader.process is not None and reader.process.poll() is not None:
        reader.close()
    if reader.process is None:
        reader.prepare()
    if reader.process is None:
        raise OSError("Local English reader unavailable")
    patch = Image.frombytes("L", size, pixels).convert("RGBA")
    raw = patch.tobytes()
    views = []
    for contrast in (False, True):
        words = recognize(raw, *size, worker=reader, run="printed-controls", label_contrast=contrast)
        result = transcription(words)
        if result["confidence"] is None or result["confidence"] < 80:
            return None
        line = result["text"].casefold()
        if not re.fullmatch(r"[a-z]+(?: [a-z]+)*", line):
            return None
        views.append(line)
    return views[0] if views[0] == views[1] else None


def stem_shapes(text):
    return text.replace("i", "|").replace("l", "|")


def resolve(candidates, requested):
    """Return a point only when every printed candidate has a consistent reading."""
    from button_print import label_match
    if not 1 <= len(candidates) <= 4:
        return None
    hits = []
    for gray, optical, point in candidates:
        if max(gray.size) > 256:
            return None
        try:
            text = stable_text(gray.size, gray.tobytes())
        except (OSError, EOFError, ValueError, ReadError):
            return None
        if text is None:
            return None
        if text == requested:
            if optical and not label_match(optical, requested)[1]:
                return None
            hits.append(point)
        elif stem_shapes(text) == stem_shapes(requested) or (optical and label_match(optical, requested)[0]):
            return None
    return hits[0] if len(hits) == 1 else None
