"""Preload both English readers before comparing decisions on a busy Mac."""
import argparse
import json
import sys
from pathlib import Path
from time import monotonic
from unittest.mock import patch

from score_panel import decisions


def measure(source, notebook, clipped):
    sys.path.insert(0, str(source))
    import menu_readback

    preparation = []
    for companion in (False, True):
        reader = menu_readback.worker(companion)
        start = monotonic()
        reader._start(start + 60)
        if reader.process is None or reader.process.poll() is not None:
            raise RuntimeError("Native reader unavailable during preload")
        preparation.append(monotonic() - start)

    errors = []
    recognize = menu_readback.recognize

    def record_error(*args, **kwargs):
        try:
            return recognize(*args, **kwargs)
        except Exception as error:
            errors.append(type(error).__name__)
            raise

    with patch.object(menu_readback, "recognize", record_error):
        rows = decisions(source, notebook, clipped=clipped)
    return {"preparation_seconds": preparation, "errors": errors, "panels": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("notebook", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--clipped", action="store_true")
    args = parser.parse_args()
    results = measure(args.source.resolve(), args.notebook.resolve(), args.clipped)
    args.output.write_text(json.dumps(results, indent=2) + "\n")
