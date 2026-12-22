"""Compare the two prompt readers on original JPEGs and time the registered subset."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from math import ceil
from pathlib import Path
import platform
import sys
from time import perf_counter_ns

import PIL


def load_scanner(source, name):
    spec = spec_from_file_location(name, source / "mask_windows.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.native_components() is not None, name
    return module


def boundaries(scanner):
    """Exercise the Python and native area guards and the portable overflow signal."""
    from ctypes import c_int32

    raw = scanner.native_components()
    storage = (c_int32 * (4 * 512))()
    for width, height, bounded, allowed in (
        (512, 512, True, True),
        (513, 512, True, False),
        (800, 600, False, True),
        (800, 601, False, False),
        (1024, 468, False, True),
        (1025, 1, False, False),
    ):
        pixels = bytes(width * height)
        assert (
            scanner.trace_components(pixels, width, height, 255, bounded=bounded) == []
        ) == allowed
        assert raw(pixels, len(pixels), width, height, 255, bounded, storage, 512) == (
            0 if allowed else -1
        )
    assert scanner.trace_components(b"", 800, 600, 255) is None
    assert raw(b"", 0, 800, 600, 255, 0, storage, 512) == -1
    pixels = bytearray(800 * 600)
    for y in (0, 2):
        for x in range(0, 800, 2):
            pixels[800 * y + x] = 255
    assert scanner.trace_components(bytes(pixels), 800, 600, 255) is None


def jpeg(folder, record):
    key = record["image"]
    data = (folder / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == key
    return data


def run(baseline, candidate, games):
    sys.path.insert(0, str(baseline))
    import agent
    from thrust_flight import pictured_retry

    for name in ("agent.py", "thrust_flight.py"):
        assert (baseline / name).read_bytes() == (candidate / name).read_bytes()
    scanners = {
        role: load_scanner(root, role)
        for role, root in (("baseline", baseline), ("candidate", candidate))
    }
    boundaries(scanners["candidate"])

    def read(data):
        return pictured_retry(
            agent.game_thumbnail(data, 800), "Space", agent.locate_game_label
        )

    hits = Counter()

    def counted(role):
        def trace(*args, **kwargs):
            result = scanners[role].trace_components(*args, **kwargs)
            if args[1:3] == (800, 600):
                hits[role, "fallback" if result is None else "native"] += 1
            return result

        return trace

    courses = {}
    sample = []
    for course, name in (
        ("A", "A-trial"),
        ("B", "repeat-B"),
        ("C", "C-trial"),
        ("D", "D-trial"),
    ):
        folder = games / name
        records = json.loads((folder / "pictures.json").read_bytes())
        assert [r["frame"] for r in records] == list(range(4, 897, 4))
        different, positive = [], []
        for index, row in enumerate(records):
            data = jpeg(folder, row)
            reads = {}
            for role in scanners:
                agent.trace_components = counted(role)
                reads[role] = read(data)
            if reads["baseline"] != reads["candidate"]:
                different.append({"frame": row["frame"], **reads})
            if reads["baseline"]:
                positive.append(row["frame"])
            if course == "B" and index in range(3, 151, 3):
                sample.append((row["frame"], data))
        courses[course] = {
            "pictures": len(records),
            "released_prompt_frames": positive,
            "differences": different,
        }

    assert (
        len(sample) == 50
        and hits["candidate", "native"]
        and not hits["baseline", "native"]
    )
    for role, scanner in scanners.items():
        agent.trace_components = scanner.trace_components
        for _, data in sample:
            read(data)
    timings = {role: [] for role in scanners}
    for block in range(6):
        for role in list(scanners)[:: 1 if block % 2 == 0 else -1]:
            agent.trace_components = scanners[role].trace_components
            times = []
            for _, data in sample:
                start = perf_counter_ns()
                read(data)
                times.append(perf_counter_ns() - start)
            timings[role].append(times)
    summary = {}
    for role, blocks in timings.items():
        pooled = sorted(ns for block in blocks for ns in block)
        summary[role] = {
            label: pooled[ceil(len(pooled) * fraction) - 1] / 1e6
            for label, fraction in (("median_ms", 0.5), ("p95_ms", 0.95))
        }
    reduction = 1 - summary["candidate"]["p95_ms"] / summary["baseline"]["p95_ms"]
    return {
        "system": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "pillow": PIL.__version__,
        "courses": courses,
        "full_frame_scans": {
            role: {kind: hits[role, kind] for kind in ("native", "fallback")}
            for role in scanners
        },
        "timed_frames": [frame for frame, _ in sample],
        "times_ns": timings,
        "summary": summary,
        "p95_reduction": reduction,
        "pictured_read_gate": not any(c["differences"] for c in courses.values())
        and reduction >= 0.10,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "candidate", "games", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    result = run(args.baseline, args.candidate, args.games)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["full_frame_scans"], result["summary"], result["pictured_read_gate"])
