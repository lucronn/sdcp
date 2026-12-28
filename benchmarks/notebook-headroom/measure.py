"""Measure the text in two Kaggle save requests with a local stand-in for the network."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


LIMIT = 1 << 20
MIN_SAVING = 102400
PARENT = "76aac12877dc3e8c9271773c349aec3c96ea1f2a27ff0e8c3aea3a20c274e263"
CANDIDATE = "912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f"


def serialize(notebook, expected, release):
    from check_upload import capture
    from stage import METADATA, NAME, metadata

    raw = notebook.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected {release} notebook")
    selection = dict(size=len(raw), notebook=expected, release=release)
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        (folder / NAME).write_bytes(raw)
        settings = metadata("local-check", selection)
        (folder / METADATA).write_text(json.dumps(settings))
        result = capture(folder, selection, "local-check")
        if capture(folder, selection, "local-check") != result:
            raise ValueError("Serializer is not deterministic")
        return result


def measure(parent, candidate, benchmarks, output):
    sys.path.insert(0, str(benchmarks / "submission-output/kaggle-save"))
    sys.path.insert(0, str(benchmarks / "submission-output/compact-policy-sources"))
    from notebook_imports import python_cells

    original, before = serialize(parent, PARENT, "rewritten-controls")
    compact, after = serialize(candidate, CANDIDATE, "notebook-headroom")
    emitted = list(python_cells(json.loads(original)))
    if len(dict(emitted)) != 34 or emitted != list(python_cells(json.loads(compact))):
        raise ValueError("Serialized notebook changed the Python files")
    saving = len(original) - len(compact)
    if saving < MIN_SAVING or len(compact) > LIMIT:
        raise ValueError("Insufficient space recovered")
    report = dict(limit_bytes=LIMIT, minimum_saving_bytes=MIN_SAVING,
                  parent=before, candidate=after, identical_modules=len(emitted),
                  saved_bytes=saving, previous_free_bytes=LIMIT - len(original),
                  free_bytes=LIMIT - len(compact), serializations_per_notebook=2)
    output.mkdir(parents=True)
    (output / "upload.ipynb").write_bytes(compact)
    (output / "serialization.json").write_text(json.dumps(after, indent=2) + "\n")
    (output / "measurement.json").write_text(json.dumps(report, indent=2) + "\n")
    print(len(original), "to", len(compact), "bytes,", saving, "saved")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "candidate", "benchmarks", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    measure(args.parent, args.candidate, args.benchmarks, args.output)
