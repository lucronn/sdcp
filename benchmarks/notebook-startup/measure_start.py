"""Time the actual practice notebook process in an empty directory and check its running server."""

import argparse
import ctypes
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import grpc

SYMBOLS = {
    "clear_search_v1.so": ["sdcp_clear_search_v1"],
    "merge_board_v1.so": [
        "sdcp_merge_table_bytes",
        "sdcp_merge_prepare",
        "sdcp_merge_slide",
        "sdcp_merge_direction",
    ],
    "change_grid_v1.so": [
        "sdcp_change_grid",
        "sdcp_rgb_changes",
        "sdcp_rgb_labels",
        "sdcp_rgb_coverage",
    ],
    "mask_windows_v1.so": [
        "sdcp_supported_pixels_v1",
        "sdcp_mask_windows_v1",
        "sdcp_components_v1",
        "sdcp_footprint_route_v1",
    ],
    "race_resize_v1.so": ["race_resize_rgb_640"],
    "jpeg_rows_v1.so": [
        "sdcp_jpeg_rows_v1",
        "sdcp_jpeg_bands_v1",
        "sdcp_sample_rgb_v1",
        "sdcp_sample_rgb_rows_v1",
        "sdcp_jpeg_half_contrast_v1",
        "sdcp_jpeg_rectangle_v1",
        "sdcp_rgb_changes_v1",
    ],
}


def launch(runner, official, notebook, root, *, path=None, absent=()):
    digest = hashlib.sha256(notebook.read_bytes()).hexdigest()
    env = dict(
        os.environ,
        PYTHONPATH=str(official),
        GGA_ROOT=str(official),
        KAGGLE_IS_COMPETITION_RERUN="1",
    )
    if path is not None:
        env["PATH"] = path
    with tempfile.TemporaryDirectory(dir=root) as folder:
        cwd = Path(folder)
        ready = cwd / "listening.json"
        with (cwd / "server.log").open("wb") as log:
            started = time.monotonic_ns()
            proc = subprocess.Popen(
                [sys.executable, str(runner), "--serve", str(notebook)],
                cwd=cwd,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                while not ready.is_file():
                    if (
                        proc.poll() is not None
                        or time.monotonic_ns() - started > 120_000_000_000
                    ):
                        raise RuntimeError((cwd / "server.log").read_text()[-3000:])
                    time.sleep(0.005)
                ready_ms = (time.monotonic_ns() - started) / 1e6
                receipt = json.loads(ready.read_text())
                assert (
                    receipt["pid"] == proc.pid and receipt["notebook_sha256"] == digest
                )
                with grpc.insecure_channel(f"127.0.0.1:{receipt['port']}") as channel:
                    grpc.channel_ready_future(channel).result(timeout=5)
                actual = sorted(p.name for p in cwd.glob("*.so"))
                assert set(actual) == set(SYMBOLS) - set(absent), (
                    actual,
                    absent,
                    (cwd / "server.log").read_text()[-1000:],
                )
                for name in actual:
                    lib = ctypes.CDLL(str(cwd / name))
                    for entry in SYMBOLS[name]:
                        getattr(lib, entry)
                assert proc.poll() is None
                result = {
                    "ready_ms": round(ready_ms, 3),
                    "notebook_sha256": digest,
                    "grpc_ready": True,
                    "checked_pid": True,
                    "loaded": actual,
                    "source_sha256": hashlib.sha256(
                        (cwd / "agent.py").read_bytes()
                    ).hexdigest(),
                }
                if absent:
                    # Exercise the released RGB resizing path from the notebook's own generated files.
                    probe = subprocess.check_output(
                        [sys.executable, "-c", FALLBACK], cwd=cwd, env=env, text=True
                    )
                    result["fallback_matches_pillow"] = json.loads(probe)["matches"]
                    assert result["fallback_matches_pillow"]
                return result
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()


FALLBACK = """from PIL import Image
import agent, json
image = Image.frombytes('RGB',(640,640), bytes(range(256)) * 4800)
assert agent.race_resize_helper() is None
expected = image.resize((320,320), Image.Resampling.BILINEAR)
got = agent.race_sample(image)
print(json.dumps({'matches':got.tobytes()==expected.tobytes()}))
"""


def run(runner, official, base, variant, root, mode):
    books = {"base": base, "variant": variant}
    if mode == "fallback":
        with tempfile.TemporaryDirectory(dir=root) as temp:
            empty = Path(temp) / "empty"
            empty.mkdir()
            none = launch(
                runner, official, variant, root, path=str(empty), absent=SYMBOLS
            )
            shim = Path(temp) / "cc"
            import shlex

            compiler = shlex.quote(shutil.which("cc"))
            shim.write_text(
                '#!/bin/sh\ncase " $* " in *race_resize_v1.so*) exit 7;; esac\nexec '
                + compiler
                + ' "$@"\n'
            )
            shim.chmod(0o755)
            one = launch(
                runner,
                official,
                variant,
                root,
                path=temp + os.pathsep + os.environ["PATH"],
                absent=["race_resize_v1.so"],
            )
            return {"no_compiler": none, "one_compile_failed": one}
    warmups = {k: launch(runner, official, book, root) for k, book in books.items()}
    pairs = []
    for i in range(6):
        order = list(books) if i % 2 == 0 else list(reversed(books))
        runs = {side: launch(runner, official, books[side], root) for side in order}
        pairs.append({"order": order, **runs})
        print(
            i + 1,
            [(k, round(runs[k]["ready_ms"])) for k in order],
            file=sys.stderr,
            flush=True,
        )
    return {
        "system": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "available_cpus": len(os.sched_getaffinity(0))
        if hasattr(os, "sched_getaffinity")
        else os.cpu_count(),
        "warmups": warmups,
        "pairs": pairs,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runner", type=Path)
    parser.add_argument("official", type=Path)
    parser.add_argument("base", type=Path)
    parser.add_argument("variant", type=Path)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("timings", "fallback"), default="timings")
    args = parser.parse_args()
    result = run(
        *(
            value.resolve()
            for value in (
                args.runner,
                args.official,
                args.base,
                args.variant,
                args.workspace,
            )
        ),
        args.mode,
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n")
