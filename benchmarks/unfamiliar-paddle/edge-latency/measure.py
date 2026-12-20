"""Replay original gateway packets and time alternating complete Agent.step calls."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
from statistics import median
import sys
import tarfile
import time
from types import ModuleType

from PIL import Image, ImageChops, ImageFilter, __version__ as pillow_version


def digest(data):
    return sha256(data).hexdigest()


def participant_modules(parent, candidate, runtime):
    notebooks = [json.loads(path.read_bytes()) for path in (parent, candidate)]
    for doc in notebooks:
        assert all(cell["id"] for cell in doc["cells"])
    def without_paddle(doc):
        return dict(doc, cells=[c for c in doc["cells"] if c["id"] != "paddle"])
    assert without_paddle(notebooks[0]) == without_paddle(notebooks[1])
    originals = {}
    for role, document in zip(("parent", "candidate"), notebooks):
        cell, = [c for c in document["cells"] if c["id"] == "paddle"]
        magic, source = "".join(cell["source"]).split("\n", 1)
        assert magic == "%%writefile paddle.py"
        name = "paddle_" + role
        mod = ModuleType(name)
        sys.modules[name] = mod
        exec(compile(source, name + ".py", "exec"), mod.__dict__)
        originals[role] = mod
    for cell in notebooks[1]["cells"]:
        source = "".join(cell["source"])
        if source.startswith("%%writefile "):
            magic, body = source.split("\n", 1)
            assert (runtime / magic.split()[1]).read_bytes() == body.encode()
    return originals


def reference(gray):
    high = gray.filter(ImageFilter.MaxFilter(3))
    low = gray.filter(ImageFilter.MinFilter(3))
    return ImageChops.subtract(high, low).point([255 if i >= 35 else 0 for i in range(256)])


def edges_at_boundaries(candidate):
    cases = []
    for size in ((1, 1), (1, 7), (6, 1), (2, 2), (3, 8), (11, 9)):
        w, h = size
        for delta in (0, 1, 34, 35, 36, 255):
            for point in {(0, 0), (w-1, h-1), (w//2, h//2), (w-1, 0)}:
                im = Image.new("L", size)
                im.putpixel(point, delta)
                cases.append(im)
                cases.append(ImageChops.invert(im))
    normal = candidate.np
    assert normal is not None
    try:
        for backend in (normal, None):
            candidate.np = backend
            for im in cases:
                assert candidate.court_outline(im).tobytes() == reference(im).tobytes(), im.size
    finally:
        candidate.np = normal
    return len(cases)


def read_archive(path):
    with tarfile.open(path, "r|xz") as archive:
        return {m.name: archive.extractfile(m).read() for m in archive}


def percentiles(samples):
    ordered = sorted(samples)
    return {"median_ms": median(ordered) / 1e6,
            "p95_ms": ordered[math.ceil(0.95 * len(ordered))-1] / 1e6}


def measure(path, parent, modules):
    from agent import Agent, game_thumbnail
    from gga.protocol import Observation, tools
    files = read_archive(path)
    assert json.loads(files["served.json"])["notebook"] == parent
    history = json.loads(files["pictures.json"])
    rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    info = history[0]["info"]
    catalog = tools(info["width"], info["height"])
    game_seconds = json.loads(files["practice.json"])["game_s"]
    assert len(history) == len(rows) == 149
    pictures = {}
    packets = []
    for row, action in zip(history, rows, strict=True):
        frames = []
        for stamp, key in row["recent"]:
            if key not in pictures:
                jpg = files["pictures/" + key + ".jpg"]
                assert digest(jpg) == key
                pictures[key] = jpg
            frames.append((stamp, pictures[key]))
        assert row["image"] == row["recent"][-1][1] == action["image_sha256"]
        assert row["frame"] == action["frame"]
        obs = Observation(image=frames[-1][1], elapsed_s=row["seconds"],
                          info=dict(info, remaining_s=round(game_seconds-row["seconds"], 5)),
                          frames=frames, held=row["held"], last_action=action["previous"], frame=row["frame"])
        packets.append((obs, (action["tool"], action["params"])))

    transform = Image.Transpose
    orientations = [(), (transform.FLIP_TOP_BOTTOM,), (transform.TRANSPOSE,),
                    (transform.TRANSPOSE, transform.FLIP_TOP_BOTTOM)]
    for key, jpg in pictures.items():
        normalized = game_thumbnail(jpg, 400).convert("L")
        for ops in orientations:
            gray = normalized
            for operation in ops:
                gray = gray.transpose(operation)
            assert modules["candidate"].court_outline(gray).tobytes() == reference(gray).tobytes(), (key, ops)

    samples = []
    for repeat in range(2):
        players = {role: Agent() for role in modules}
        for i, (obs, expected) in enumerate(packets):
            roles = ("parent", "candidate") if (repeat+i) % 2 == 0 else ("candidate", "parent")
            sample = {"repeat": repeat, "turn": i+1, "frame": obs.frame, "first": roles[0]}
            for role in roles:
                sys.modules["paddle"] = modules[role]
                start_wall = time.perf_counter_ns()
                start_cpu = time.thread_time_ns()
                action = players[role].step(obs, catalog)
                cpu = time.thread_time_ns() - start_cpu
                wall = time.perf_counter_ns() - start_wall
                assert (action.tool, action.params) == expected, (role, i, action, expected)
                assert isinstance(players[role].unfamiliar.paddle, modules[role].PaddlePlayer)
                sample[role] = {"cpu_ns": cpu, "wall_ns": wall}
            samples.append(sample)
    timings = {role: {clock: percentiles([s[role][clock] for s in samples if s["turn"] >= 22])
                       for clock in ("cpu_ns", "wall_ns")} for role in modules}
    old, new = (timings[role]["cpu_ns"] for role in ("parent", "candidate"))
    ratios = {key: old[key]/new[key] for key in old}
    return {"archive_sha256": digest(path.read_bytes()), "decisions": len(packets),
            "tools": dict(Counter(action[0] for _, action in packets)),
            "delivered_images": sum(len(p["recent"]) for p in history),
            "unique_pictures": len(pictures), "outlines_checked": len(pictures)*len(orientations),
            "timings": timings, "cpu_speedup": ratios,
            "passed": ratios["median_ms"] >= 2 and new["p95_ms"] <= 0.70*old["p95_ms"],
            "samples": samples}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "candidate", "runtime", "kit", "recordings", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    runtime = args.runtime.resolve()
    sys.path[:0] = [str(runtime), str(args.kit.resolve())]
    mods = participant_modules(args.parent, args.candidate, runtime)
    parent_hash = digest(args.parent.read_bytes())
    report = {"parent": parent_hash, "candidate": digest(args.candidate.read_bytes()),
              "host": platform.system(), "machine": platform.machine(), "python": platform.python_version(),
              "pillow": pillow_version, "numpy": mods["candidate"].np.__version__,
              "boundary_cases_per_backend": edges_at_boundaries(mods["candidate"]), "games": {}}
    for game in ("trial-a", "trial-b", "trial-mouse"):
        report["games"][game] = measure(args.recordings / (game + ".tar.xz"), parent_hash, mods)
    report["passed"] = all(g["passed"] for g in report["games"].values())
    args.output.write_text(json.dumps(report, separators=(",", ":")) + "\n")
    print(json.dumps({game: g["cpu_speedup"] for game, g in report["games"].items()}, indent=2))
    sys.exit(0 if report["passed"] else 1)
