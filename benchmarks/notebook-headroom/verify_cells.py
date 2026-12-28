"""Check the seven packing changes and time the actual Python-writing cells in IPython."""

from argparse import ArgumentParser
from contextlib import chdir, redirect_stderr, redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from platform import python_version
from runpy import run_path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import IPython
from IPython.core.interactiveshell import InteractiveShell


PRACTICE_PARENT = "76aac12877dc3e8c9271773c349aec3c96ea1f2a27ff0e8c3aea3a20c274e263"
PREVIOUS = {"corridor", "moving-lanes", "flap-flight", "minefield", "paddle"}
ADDITIONS = {
    "falling-blocks", "jpeg-rows-module", "card-pairs", "flash-sequence",
    "crate-puzzle", "thrust-flight", "growing-trail",
}
PAIRS = 5


def check_layout(parent, candidate):
    if dict(parent, cells=candidate["cells"]) != candidate:
        raise ValueError("Notebook metadata or format changed")
    ids = [cell["id"] for cell in parent["cells"]]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate parent cell ID")
    if ids[0] != "agent" or ids[-2:] != ["native-helpers", "server"]:
        raise ValueError("Unexpected agent, native setup or server position")
    if not (PREVIOUS | ADDITIONS).issubset(ids):
        raise ValueError("Missing policy cell")
    for before, after in zip(parent["cells"], candidate["cells"], strict=True):
        key = before["id"]
        if before["cell_type"] != "code":
            raise ValueError(f"Expected a code cell for {key}")
        expected = dict(before, source=after["source"]) if key in ADDITIONS else before
        if after != expected:
            raise ValueError(f"Unexpected cell change or reordering at {key}")


def inspect_modules(cells, source, reader, packed):
    modules = {}
    programs = []
    for cell in cells:
        key = cell["id"]
        program = "".join(cell["source"])
        # Each cell must account for exactly one file, including on the old writefile path.
        (name, body), = reader["python_cells"]({"cells": [cell]})
        if name in modules:
            raise ValueError(f"Duplicate module {name}")
        expected_id = "jpeg-rows-module" if name == "jpeg_rows.py" else name[:-3].replace("_", "-")
        if key != expected_id:
            raise ValueError(f"Wrong module {name} in {key}")
        prefix = "# Packed Python module " if key in packed else "%%writefile "
        if not program.startswith(f"{prefix}{name}\n"):
            raise ValueError(f"Unexpected header for {name}")
        if body != (source / name).read_bytes():
            raise ValueError(f"Source bytes differ for {name}")
        if key in ADDITIONS and key in packed and program != reader["packed_source"](name, body):
            raise ValueError(f"Unexpected packed representation for {name}")
        modules[name] = body
        programs.append(program)
    return modules, programs


def execute(shell, programs, expected):
    timings = []
    with TemporaryDirectory() as folder, chdir(folder), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        root = Path.cwd()
        for overwrite in (False, True):
            if overwrite:
                # A skipped write must fail even when the first pass produced the right file.
                for name in expected:
                    (root / name).write_bytes(b"stale output\n")
            start = perf_counter_ns()
            for program in programs:
                shell.run_cell(program, store_history=False).raise_error()
            timings.append(round((perf_counter_ns() - start) / 1e6, 3))
            if {path.name for path in root.iterdir()} != expected.keys():
                raise ValueError("IPython emitted a different set of files")
            for name, body in expected.items():
                path = root / name
                if path.is_symlink() or not path.is_file() or path.read_bytes() != body:
                    raise ValueError(f"IPython output differs for {name} (overwrite={overwrite})")
    return timings


def compare(parent, candidate, source):
    old, new = parent.read_bytes(), candidate.read_bytes()
    original, compact = json.loads(old), json.loads(new)
    parent_hash = sha256(old).hexdigest()
    cells = original["cells"]
    if len(cells) not in (30, 36):
        raise ValueError("Expected the development or practice build")
    if len(cells) == 36 and parent_hash != PRACTICE_PARENT:
        raise ValueError("Expected the issue 374 practice notebook")
    check_layout(original, compact)
    reader = run_path(str(source / "notebook_imports.py"))
    expected, before = inspect_modules(cells[:-2], source, reader, PREVIOUS)
    restored, after = inspect_modules(compact["cells"][:-2], source, reader, PREVIOUS | ADDITIONS)
    if restored != expected:
        raise ValueError("Restored Python files differ from the parent")

    shell = InteractiveShell.instance()
    programs = {"parent": before, "compact": after}
    durations = {"parent": [], "compact": []}
    for pair in range(PAIRS):
        for label in (programs if pair % 2 == 0 else reversed(programs)):
            durations[label].append(execute(shell, programs[label], expected))
    return {
        "parent": parent_hash, "candidate": sha256(new).hexdigest(),
        "python": python_version(), "ipython": IPython.__version__,
        "cell_count": len(cells), "changed_cell_ids": sorted(ADDITIONS),
        "packed_cell_ids": sorted(PREVIOUS | ADDITIONS),
        "native_cell_sha256": sha256("".join(cells[-2]["source"]).encode()).hexdigest(),
        "server_cell_sha256": sha256("".join(cells[-1]["source"]).encode()).hexdigest(),
        "source_file_count": len(expected), "python_bytes": sum(map(len, expected.values())),
        "source_files": {
            name: {"bytes": len(body), "sha256": sha256(body).hexdigest()}
            for name, body in sorted(expected.items())
        },
        "pairs": PAIRS, "cell_setup_ms": durations,
        "median_ms": {
            label: {"empty_directory": median(row[0] for row in samples),
                    "overwrite": median(row[1] for row in samples)}
            for label, samples in durations.items()
        },
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("parent", "candidate", "source", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = compare(args.parent, args.candidate, args.source)
    with args.output.open("x", encoding="utf-8") as stream:
        print(json.dumps(result, indent=2, allow_nan=False), file=stream)
    print(result["source_file_count"], "files matched", result["median_ms"])
