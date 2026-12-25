"""Run the current production reader on the 24 published native editor changes."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
from zipfile import ZipFile

from PIL import Image

HERE = Path(__file__).resolve().parent


def time_edits(project):
    sys.path.insert(0, str(project.resolve()))
    from deploy.vps.text_readback import LocalOCR
    from experiments.first_changed_text.controls import METHODS, read

    sources = json.loads((HERE / "holdout.json").read_bytes())["results"]
    previous = json.loads((HERE / "controls.json").read_bytes())
    originals = {(r["trial"],r["action"]):r["methods"] for r in previous["results"]}
    rows = []
    worker = LocalOCR()
    try:
        with ZipFile(HERE / "source-pairs.zip") as archive:
            for case, src in enumerate(sources):
                stem = "holdout/" + src["trial"] + "-" + src["group"]
                pair = []
                for suffix, digest in zip(("before", "after"), src["pixel_hashes"], strict=True):
                    with Image.open(BytesIO(archive.read(stem + "-" + suffix + ".png"))) as image:
                        pixels = image.convert("RGBA").tobytes()
                    assert sha256(pixels).hexdigest() == digest
                    pair.append(pixels)
                read(src, pair, "full", worker)
                if worker.unavailable or worker.process is None:
                    raise RuntimeError("The native English OCR worker could not start")
                results = {name:[] for name in METHODS}
                for rotation in range(3):
                    start = (case + rotation) % len(METHODS)
                    for name in METHODS[start:] + METHODS[:start]:
                        begin = perf_counter_ns()
                        text, pixels = read(src, pair, name, worker)
                        elapsed = (perf_counter_ns() - begin) / 1e6
                        expected = originals[src["trial"],src["group"]][name]
                        assert (text, pixels) == (expected["text"], expected["pixels"])
                        results[name].append(round(elapsed, 3))
                rows.append({"trial":src["trial"], "action":src["group"], "ms":results})
    finally:
        worker.close()
    summary = {}
    for name in METHODS:
        values = list(originals.values())
        summary[name] = {"median_ms":round(median(median(r["ms"][name]) for r in rows),3),
                         "median_pixels":median(v[name]["pixels"] for v in values),
                         "expected_word_found":sum(v[name]["found"] for v in values)}
    assert len(rows) == len(originals) == 24
    return {"unit":"Native pixels already in memory to OCR result, Apple silicon Mac. Three rotated warm reads per method and edit.",
            "same_transcriptions_and_pixel_counts":len(rows)*len(METHODS), "measurements":rows, "summary":summary}


if __name__ == "__main__":
    project, output = map(Path, sys.argv[1:])
    result = time_edits(project)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["summary"])
