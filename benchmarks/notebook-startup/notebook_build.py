"""Prepare the competition notebook's optional native accelerators."""
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def build_native_helpers(sources):
    compiler = shutil.which("cc")
    if compiler is None:
        return dict.fromkeys(sources, False)

    def build_one(name):
        destination = Path(name)
        if name == "jpeg_rows_v1.so":
            from jpeg_rows import build
            return build(sources[name], destination)
        try:
            with tempfile.TemporaryDirectory(dir=destination.parent) as work:
                output = Path(work) / destination.name
                command = [compiler, "-std=c11", "-O3", "-fPIC", "-shared", "-x", "c", "-", "-o", str(output)]
                result = subprocess.run(command, input=sources[name], text=True, capture_output=True, timeout=15,
                                        check=False)
                if result.returncode:
                    return False
                output.replace(destination)
                return True
        except (OSError, subprocess.TimeoutExpired):
            return False

    cpus = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    workers = min(3, cpus or 1, len(sources))
    if workers <= 1:
        return {name: build_one(name) for name in sources}
    try:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            return dict(zip(sources, pool.map(build_one, sources)))
    except RuntimeError as error:
        if "can't start new thread" not in str(error):
            raise
        return {name: build_one(name) for name in sources}
