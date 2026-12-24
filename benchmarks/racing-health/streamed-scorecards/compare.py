"""Compare the ordinary score-sheet collectors on the same original race recordings."""

from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from PIL import Image

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
REPO = HEALTH.parents[1]
BASELINE = "9732d2e6de3b07dcafb53652e0243a1d0c809de4"
MODULES = {
    "cards": "successive-obstacles/cards.py",
    "race_archives": "visible-lookahead/race_archives.py",
    "scorecards": "one-more-outward-tick/scorecards.py",
}


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def worker(mode, archives, study, storage):
    sys.path.insert(0, str(HEALTH / "one-more-outward-tick"))
    with TemporaryDirectory() as code:
        if mode == "extracted":
            for name, relative in MODULES.items():
                path = Path(code) / (name + ".py")
                original = "benchmarks/racing-health/" + relative
                path.write_bytes(subprocess.check_output(
                    ["git", "show", f"{BASELINE}:{original}"], cwd=REPO
                ))
                module = load(name, path)
        else:
            import scorecards as module

        volumes = []
        writes = []
        inspecting = False

        def audit(event, args):
            if inspecting and event == "open":
                path, _, flags = args
                if isinstance(path, (str, bytes)) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
                    writes.append(os.fsdecode(path))

        def counted_extract(item, archive, folder):
            unpack(item, archive, folder)
            files = [p for p in folder.rglob("*") if p.is_file()]
            # Count each original inode once, even when both entrants share its JPEGs.
            entries = {s.st_ino: s for s in (p.stat() for p in files)}
            volumes.append(dict(
                road=folder.name, paths=len(files), unique_files=len(entries),
                file_bytes=sum(s.st_size for s in entries.values()),
                allocated_bytes=sum(s.st_blocks * 512 for s in entries.values()),
            ))

        with ExitStack() as stack:
            if storage and mode == "extracted":
                unpack = module.unpack_archive
                stack.enter_context(patch.object(module, "unpack_archive", counted_extract))
            if storage:
                sys.addaudithook(audit)
            inspecting = storage
            start = perf_counter()
            sheet, events, boxes = module.collect(archives, study)
            elapsed = perf_counter() - start
            inspecting = False

        registered = json.loads((study / "score-crops.json").read_bytes())
        if events != registered:
            raise ValueError("An exposure or its order differs")
        with Image.open(study / "scorecards.png") as saved:
            if sheet.size != saved.size or sheet.tobytes() != saved.convert("RGB").tobytes():
                raise ValueError("The score-sheet pixels differ")
        for key, box in boxes.items():
            if sha256(sheet.crop(box).tobytes()).hexdigest() != key:
                raise ValueError("Wrong printed score pixels")
        result = dict(
            seconds=elapsed, crops=len(events), exposures=sum(map(len, events.values())),
            events_sha256=sha256(json.dumps(events, sort_keys=True).encode()).hexdigest(),
            sheet_rgb_sha256=sha256(sheet.tobytes()).hexdigest(),
        )
        if storage:
            result.update(writable_opens=len(writes), extracted=volumes)
            if mode == "streamed" and writes:
                raise ValueError(f"Unexpected file written during score reconstruction: {writes[0]}")
        return result


def compare(archives, study):
    def run(mode, storage=False):
        command = [sys.executable, __file__, archives, "--study", study, "--worker", mode]
        if storage:
            command.append("--storage")
        value = json.loads(subprocess.check_output(command))
        print(f"{mode} {value['seconds']:.2f} s", file=sys.stderr, flush=True)
        return value

    runs = []
    for order in (("extracted", "streamed"), ("streamed", "extracted"), ("extracted", "streamed")):
        runs.append({mode: run(mode) for mode in order})
    disk = {mode: run(mode, storage=True) for mode in ("extracted", "streamed")}
    outputs = [v for pair in [*runs, disk] for v in pair.values()]
    for key in ("crops", "exposures", "events_sha256", "sheet_rgb_sha256"):
        if len({v[key] for v in outputs}) != 1:
            raise ValueError(f"Collectors differ on {key}")
    medians = {mode: median(pair[mode]["seconds"] for pair in runs) for mode in disk}
    return dict(
        baseline_commit=BASELINE, study=study.name, os=platform.system(),
        machine=platform.machine(), python=platform.python_version(),
        timed_pairs=runs, storage=disk, median_seconds=medians,
        speedup=medians["extracted"] / medians["streamed"],
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("--study", type=Path, default=HEALTH / "one-extra-detour-tick")
    parser.add_argument("--worker", choices=("extracted", "streamed"))
    parser.add_argument("--storage", action="store_true")
    args = parser.parse_args()
    if args.worker:
        result = worker(args.worker, args.archives.resolve(), args.study.resolve(), args.storage)
    else:
        result = compare(args.archives.resolve(), args.study.resolve())
    print(json.dumps(result, indent=2))
