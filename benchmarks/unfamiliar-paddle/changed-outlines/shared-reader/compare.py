"""Compare one shared native helper with its predecessor on identical game and editor frames."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import sys
import tarfile
from time import thread_time_ns
from unittest.mock import patch

from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
import measure

CASES = {"breakout": "trial-a", "pong": "trial-b", "mouse_breakout": "trial-mouse"}
PIN = "1046c717e3bee09728fe8426f48f6ed930e98fde1864b45fef931c460e8aad20"


def digest(data):
    return sha256(data).hexdigest()


def compile_pair(work, source):
    original = source / "sdcp_change_grid.c"
    if digest(original.read_bytes()) != PIN:
        raise ValueError("Unexpected starting implementation")
    work.mkdir(parents=True)
    functions, files = {}, {}
    for name in ("before", "after"):
        folder = work / name
        folder.mkdir()
        target = folder / original.name
        shutil.copyfile(original, target)
        if name == "after":
            subprocess.run(["patch", "-p1", "-i", HERE / "outline.patch"], cwd=folder, check=True)
        binary = folder / "change_grid.so"
        subprocess.run(["cc", "-O3", "-std=c11", "-fPIC", "-shared", target, "-o", binary], check=True)
        function = ctypes.CDLL(str(binary)).sdcp_contrast_outline_v1
        function.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_int,
                             ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t]
        function.restype = ctypes.c_int
        functions[name] = function
        files[name] = digest(target.read_bytes())
    return functions, files


def editors():
    home = REPO / "site/word-history"
    groups = []
    for case in json.loads((home / "readings.json").read_bytes())["cases"]:
        x, y, w, h = case["field"]
        sequence = []
        for record in case["sequence"]:
            path = home / "frames" / (record["image"] + ".png")
            assert digest(path.read_bytes()) == record["image"]
            with Image.open(path) as image:
                roi = image.crop((x, y, x + w, y + h)).convert("RGBA")
            assert digest(roi.tobytes()) == record["field_sha256"]
            sequence.append(roi.convert("L"))
        groups.append(sequence)
    return groups


def court(recording, function):
    from change_scan import ContrastOutline
    requests = measure.packets(recording)
    pictures = []
    original = ContrastOutline.read
    def record(reader, image, threshold):
        assert threshold == 35
        pictures.append(image.copy())
        return original(reader, image, threshold)
    with patch("change_scan.contrast_reader", return_value=function), patch.object(ContrastOutline, "read", record):
        moves, _ = measure.play(*requests)
    with tarfile.open(recording) as archive:
        rows = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
    live = [[r["tool"], r["params"]] for r in rows]
    assert len(moves) == len(live) == 149 and pictures
    return [pictures], requests, live


def verify(groups, functions):
    from change_scan import ContrastOutline
    ledger = sha256()
    calls = positions = updated = 0
    for sequence in groups:
        readers = [ContrastOutline(fn) for fn in functions.values()]
        for image in sequence:
            expected = measure.reference(image)
            for reader in readers:
                assert reader.read(image, 35).tobytes() == expected
            assert readers[0].updated == readers[1].updated
            ledger.update(sha256(expected).digest())
            calls += 1
            positions += image.width * image.height
            updated += readers[0].updated
    return dict(calls=calls, pixels=positions, recomputed=updated, masks_sha256=ledger.hexdigest())


def reader_time(groups, fn, repeats):
    from change_scan import ContrastOutline
    start = thread_time_ns()
    for _ in range(repeats):
        for sequence in groups:
            reader = ContrastOutline(fn)
            for image in sequence:
                reader.read(image, 35)
    return (thread_time_ns() - start) / repeats / 1e6


def summary(samples):
    medians = {k: median(v) for k, v in samples.items()}
    return {"samples_ms": samples, "median_ms": medians,
            "reduction": 1 - medians["after"] / medians["before"]}


def boundaries(functions):
    from change_scan import ContrastOutline
    from PIL import ImageChops, ImageFilter
    from random import Random

    count = 0
    for width, height in ((1, 1), (1, 17), (33, 1), (31, 7), (33, 9), (64, 16), (91, 37)):
        random = Random(width * 100 + height)
        image = Image.frombytes("L", (width, height), random.randbytes(width * height))
        readers = [ContrastOutline(fn) for fn in functions.values()]
        for threshold in (0, 1, 35, 254, 255):
            points = [(0, 0), (width - 1, height - 1), (min(width - 1, 32), min(height - 1, 8))]
            for point in (None, *points, None):
                if point is not None:
                    image.putpixel(point, image.getpixel(point) ^ 255)
                high = image.filter(ImageFilter.MaxFilter(3))
                low = image.filter(ImageFilter.MinFilter(3))
                expected = ImageChops.subtract(high, low).point([255 if v >= threshold else 0 for v in range(256)])
                for reader in readers:
                    assert reader.read(image, threshold).tobytes() == expected.tobytes()
                assert readers[0].updated == readers[1].updated
                count += 1
            assert readers[0].updated == 0
    return count


def compare(work, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    functions, files = compile_pair(work, source)
    border_cases = boundaries(functions)
    cases = {}
    albums = HERE.parents[1] / "pointer/acknowledged/mac"
    for name, asset in CASES.items():
        cases[name] = court(albums / (asset + ".tar.xz"), functions["before"])
    cases["editors"] = editors(), None, None
    data = {}
    for name, (groups, requests, live) in cases.items():
        check = verify(groups, functions)
        samples = {lane: [] for lane in functions}
        callback = {lane: [] for lane in functions}
        actions = {}
        for run in range(7):
            for lane in list(functions)[::1 if run % 2 == 0 else -1]:
                fn = functions[lane]
                samples[lane].append(reader_time(groups, fn, 20 if name == "editors" else 2))
                if requests:
                    with patch("change_scan.contrast_reader", return_value=fn):
                        controls, ns = measure.play(*requests)
                    if lane in actions:
                        assert controls == actions[lane]
                    actions[lane] = controls
                    callback[lane].append(sum(ns) / 1e6)
        entry = dict(verification=check, reader=summary(samples))
        if requests:
            assert actions["before"] == actions["after"]
            entry.update(whole_player=summary(callback), matched_previous=len(live),
                         matched_recorded=sum(a == b for a, b in zip(actions["after"], live, strict=True)))
        data[name] = entry
        print(name, check["calls"], entry["reader"]["median_ms"], flush=True)
    result = dict(host=platform.platform(), compiler=subprocess.check_output(["cc", "--version"],text=True).splitlines()[0],
                  flags=["-O3", "-std=c11", "-fPIC", "-shared"], source_sha256=files, boundary_cases=border_cases, cases=data,
                  accepted=all(case["reader"]["reduction"] >= .15 and
                               case.get("matched_recorded",149) == 149 for case in data.values()))
    (work / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    compare(*(Path(s).resolve() for s in sys.argv[1:]))
