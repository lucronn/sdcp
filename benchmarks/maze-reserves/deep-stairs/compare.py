"""Run both public packages on one camera in alternating fresh processes."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import platform
from runpy import run_path
from statistics import median
import subprocess
import sys

from build_trial import BENCH, CAMERA, HERE, PARENT, build_trial, read

CASES = {"nov12": (999, 2), "nov16": (1199, 4), "nov17": (1199, 2)}


def install(work):
    stage = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    base = work / "base"
    stage(base, notebook_release=read(PARENT / "selection.json"), keep_source_archive=True)
    kit, book, source = base / "kit", base / "sdcp-contest.ipynb", base / "source"
    cell, = (c for c in read(book)["cells"] if c["id"] == "native-helpers")
    helpers = read(PARENT / "package.json")["native_helpers"]
    command = "".join(cell["source"]) + f"\nassert sorted(results) == {helpers!r} and all(results.values())"
    subprocess.run([sys.executable, "-c", command], cwd=source, check=True)
    candidate = build_trial(base / "practice-source.tar.gz", kit, work / "trial")
    if candidate != read(HERE / "package.json"):
        raise ValueError("Rebuilt trial differs from frozen package")
    return kit, source, book, work / "trial"


def run(root, case, kit, source, book, trial, camera):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    sys.path.insert(0, str(CAMERA))
    import measure
    if camera is None:
        cache = root / "cache"
        cache.mkdir()
        camera, _ = measure.camera(case, cache, root)
    inputs = {"selected": (source, book), "trial": (trial / "installed", trial / "sdcp-contest.ipynb")}
    pins = {"selected": read(PARENT / "package.json"), "trial": read(HERE / "package.json")}
    for role, (installed, notebook) in inputs.items():
        if sha256(notebook.read_bytes()).hexdigest() != pins[role]["notebook"]:
            raise ValueError("Notebook identity mismatch")
        for cell in read(notebook)["cells"]:
            header, _, content = "".join(cell["source"]).partition("\n")
            if header in ("%%writefile mask_windows.py", "%%writefile agent.py"):
                if content.rstrip("\n") != (installed / header.split()[1]).read_text().rstrip("\n"):
                    raise ValueError(header)
    if case == "nov16":
        verified = subprocess.check_output([sys.executable, "-B", HERE / "verify_ink.py", trial / "installed"])
        (evidence / "ink.txt").write_bytes(verified)
    count, pairs = CASES[case]
    records = []
    for i in range(pairs):
        folder = evidence / str(i + 1)
        order = list(inputs) if i % 2 == 0 else list(reversed(inputs))
        runs = {}
        for role in order:
            modules, notebook = inputs[role]
            subprocess.run([sys.executable, "-B", CAMERA / "replay.py", modules, kit, camera,
                            notebook, folder / role], check=True)
            runs[role] = read(folder / role / "run.json")
        comparison = measure.compare(folder / "selected", folder / "trial")
        records.append(dict(order=order, runs=runs, comparison=comparison))
        if not comparison["matched"] or any(
                r["matches_recorded_actions"] != count or r["frames"] != count for r in runs.values()):
            measure.save(evidence / "mismatch.json", records)
            raise ValueError("Camera evidence or controls diverged")
    summary = {name: {metric: median(row["runs"][name][metric] for row in records)
                      for metric in ("total_ms", "p95_ms")} for name in inputs}
    saved = 100 * (1 - summary["trial"]["total_ms"] / summary["selected"]["total_ms"])
    passed = saved >= -2
    if case == "nov16":
        passed = saved >= 4 and summary["trial"]["p95_ms"] < summary["selected"]["p95_ms"]
    result = dict(case=case, host=platform.system(), machine=platform.machine(), turns=count,
                  camera_sha256=sha256((camera / "decisions.zst").read_bytes()).hexdigest(),
                  medians=summary, cpu_saved_percent=saved, passed=passed, pairs=records)
    measure.save(evidence / "summary.json", result)
    print(summary, saved, flush=True)
    if case == "nov16":
        for role, (modules, notebook) in inputs.items():
            subprocess.run([sys.executable, "-B", CAMERA / "trace.py", modules, kit, camera, notebook,
                            evidence / "1" / role, evidence / (role + "-reads.json")], check=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--local", nargs=5, type=Path, metavar=("KIT", "SOURCE", "BOOK", "TRIAL", "CAMERA"))
    options = parser.parse_args()
    root = options.directory.resolve()
    root.mkdir(parents=True)
    paths = [p.resolve() for p in options.local] if options.local else [*install(root), None]
    run(root, options.case, *paths)
