"""Repack the two pinned cameras, audit every JPEG, and time the original and current frame CLI."""

import argparse
from hashlib import file_digest, sha256
from itertools import accumulate
import gzip
import json
import math
from pathlib import Path
import platform
import shutil
from statistics import median
import subprocess
import sys
import tarfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
CAMERA = HERE.parent
BENCH = HERE.parents[3]
PINS = BENCH / "maze-reserves/visible-charge/mac-archives.json"
CASES = {"mac100": 499, "mac200": 999}
FROZEN = "486c94e91f33e73bd605eb8553d3af615dfde771"
CAMERA_REL = "benchmarks/maze-flower-approach/shared-arrow/ten-minutes/camera_stream.py"
sys.path.insert(0, str(CAMERA))
from camera_stream import frame_at, frames
from camera_seek import block_decoder, indexed_writer, read_table


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def assets(folder, release, names, index):
    pins = json.loads(index.read_bytes())
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = folder / name
        if not path.exists():
            subprocess.run(["gh", "release", "download", release, "-R", "lucronn/sdcp",
                            "-p", name, "-D", folder], check=True)
        if path.stat().st_size != pins[name]["bytes"] or digest(path) != pins[name]["sha256"]:
            raise ValueError(f"Unexpected original asset {name}")


def timed(script, folder, frame, output, expected):
    start = perf_counter_ns()
    subprocess.run([sys.executable, script, folder, str(frame), output], check=True,
                   stdout=subprocess.DEVNULL)
    ms = (perf_counter_ns() - start) / 1e6
    assert digest(output) == expected
    output.unlink()
    return ms


def compare(case, source, work, old_cli, old_verify, expected_count):
    rows = list(map(json.loads, gzip.decompress((source / "turns.jsonl.gz").read_bytes()).splitlines()))
    assert len(rows) == expected_count
    original = source / "decisions.zst"
    revised = work / case
    revised.mkdir()
    (revised / "turns.jsonl.gz").hardlink_to(source / "turns.jsonl.gz")
    archive = revised / "decisions.zst"
    with indexed_writer(archive) as writer:
        for row, jpeg in frames(original, rows):
            writer.write(jpeg)
    # A pre-change decoder must recover all the original pictures too.
    verified = sum(1 for _ in old_verify(archive, rows))
    assert verified == len(rows)
    with archive.open("rb") as packed:
        table = read_table(packed)
    assert table and len(table) > 1
    boundaries = set(accumulate(raw for _, raw in table))
    future = 0
    targets = []
    for i, row in enumerate(rows):
        future += row["image_bytes"]
        if future in boundaries:
            targets.append(row)
            if i+1 < len(rows):
                targets.append(rows[i+1])
    assert len(targets) == 2 * len(table) - 1
    targets.insert(0, rows[0])
    for row in targets:
        checked, jpeg = frame_at(archive, iter(rows), row["frame"])
        assert checked == row and sha256(jpeg).hexdigest() == row["image_sha256"]
    target = rows[math.ceil(.90 * len(rows)) - 1]
    output = work / "checked.jpg"
    current = CAMERA / "camera_stream.py"
    samples = {"original": [], "seekable": []}
    commands = {"original": (old_cli, source), "seekable": (current, revised)}
    for script, folder in commands.values():
        timed(script, folder, target["frame"], output, target["image_sha256"])
    timed(current, source, target["frame"], output, target["image_sha256"])
    for i in range(4):
        for mode in (("original", "seekable") if i % 2 == 0 else ("seekable", "original")):
            samples[mode].append(timed(*commands[mode], target["frame"], output, target["image_sha256"]))
    ms = {key: median(v) for key, v in samples.items()}
    sizes = {"original": original.stat().st_size, "seekable": archive.stat().st_size}
    speedup = ms["original"] / ms["seekable"]
    growth = sizes["seekable"] / sizes["original"] - 1
    return dict(decisions=verified, blocks=len(table), checked_boundary_frames=[r["frame"] for r in targets],
                target_frame=target["frame"], target_seconds=target["seconds"], target_sha256=target["image_sha256"],
                original_sha256=digest(original), seekable_sha256=digest(archive), sizes=sizes, growth=growth,
                lookup_ms=samples, median_ms=ms, speedup=speedup, passed=speedup >= 3 and growth <= .15)


def run(storage, work, output):
    cases = {k: (n, "mac-checks-records.tar.gz", k + "/turns.jsonl.gz", k + "-decisions.zst")
             for k, n in CASES.items()}
    previous = ["mac-checks-records.tar.gz", *(case[3] for case in cases.values())]
    assets(storage, "maze-visible-charge", previous, PINS)
    records = "ubuntu-nov17-practice-records.tar.gz"
    camera = "ubuntu-nov17-trial-decisions.zst"
    assets(storage, "maze-last-point-pickup", [records, camera], PINS.parent / "last-point/archives.json")
    cases["nov17"] = (1199, records, "trial/turns.jsonl.gz", camera)
    work.mkdir(parents=True)
    old = work / "old.py"
    raw = subprocess.check_output(["git", "show", f"{FROZEN}:{CAMERA_REL}"], cwd=BENCH)
    old.write_bytes(raw)
    from runpy import run_path
    old_frames = run_path(str(old))["frames"]
    results = {}
    for case, (count, bundle, ledger, stream) in cases.items():
        source = work / ("previous-" + case)
        source.mkdir()
        with tarfile.open(storage / bundle) as records:
            (source / "turns.jsonl.gz").write_bytes(records.extractfile(ledger).read())
        try:
            (source / "decisions.zst").hardlink_to(storage / stream)
        except OSError:
            shutil.copyfile(storage / stream, source / "decisions.zst")
        results[case] = compare(case, source, work, old, old_frames, count)
    result = dict(host=platform.platform(), machine=platform.machine(), python=platform.python_version(),
                  zstd=subprocess.check_output(["zstd","--version"], text=True).strip(),
                  native_block_decoder=block_decoder() is not None,
                  original_cli_sha256=sha256(raw).hexdigest(), cases=results,
                  passed=all(case["passed"] for case in results.values()))
    output.write_text(json.dumps(result, indent=2) + "\n")
    for name, case in results.items():
        print(name, case["median_ms"], case["speedup"], case["growth"], case["passed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("assets", "work", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    run(*(v.resolve() for v in (args.assets, args.work, args.output)))
