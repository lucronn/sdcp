"""Verify a specific private Kaggle version against a staged release and its saved Parquet."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from kaggle.api.kaggle_api_extended import KaggleApi

from run_save import check_output
from stage import COMPETITION, METADATA, NAME


def cells(book):
    return [(c["id"], c["cell_type"], "".join(c["source"])) for c in book["cells"]]


def check(api, bundle, version, destination, seconds, *, retain_notebook=False, retain_helpers=False):
    settings = json.loads((bundle / METADATA).read_bytes())
    source = (bundle / NAME).read_bytes()
    if version < 1:
        raise ValueError("Pass the version number returned by Kaggle")
    tag = f"{settings['id']}/{version}"
    deadline = time.monotonic() + seconds
    while True:
        response = api.kernels_status(tag)
        status = response.status.name
        if status == "COMPLETE":
            break
        if status not in {"QUEUED", "NEW_SCRIPT", "RUNNING"}:
            raise RuntimeError(f"Kaggle version {version} ended with {status}. {response.failure_message}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Kaggle version {version} is still {status}")
        time.sleep(min(12, max(0, deadline - time.monotonic())))

    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as temp:
        work = Path(temp)
        pulled, output = work / "source", work / "output"
        api.kernels_pull(tag, str(pulled), metadata=True, quiet=True)
        remote = json.loads((pulled / METADATA).read_bytes())
        expected = {"id": settings["id"], "is_private": True, "enable_internet": False,
                    "enable_gpu": False, "enable_tpu": False, "language": "python",
                    "kernel_type": "notebook", "competition_sources": [COMPETITION],
                    "dataset_sources": [], "kernel_sources": [], "model_sources": []}
        if any(remote.get(key) != value for key, value in expected.items()):
            raise ValueError("Kaggle reports different notebook settings or competition inputs")
        file = Path(remote["code_file"])
        if file.name != str(file):
            raise ValueError("Unexpected source filename from Kaggle")
        returned = (pulled / file).read_bytes()
        loaded = cells(json.loads(returned))
        if loaded != cells(json.loads(source)):
            raise ValueError("The version downloaded from Kaggle has different cells")
        api.kernels_output(tag, str(output), file_pattern=r"^(?:submission\.parquet|[a-z_]+_v1\.so)$",
                           force=True, quiet=True)
        saved = output / "submission.parquet"
        result = check_output(saved)
        helpers = sorted(p.name for p in output.glob("*.so") if p.read_bytes().startswith(b"\x7fELF"))
        if retain_helpers:
            built = sorted(output.glob("*.so"))
            if not built or [p.name for p in built] != helpers:
                raise ValueError("Expected ELF files in the Kaggle native outputs")
            collected = work / "helpers"
            collected.mkdir()
            for path in built:
                path.replace(collected / path.name)
            existing = destination / "helpers"
            if existing.exists():
                if sorted(p.name for p in existing.iterdir()) != helpers or any(
                    (existing / name).read_bytes() != (collected / name).read_bytes() for name in helpers
                ):
                    raise ValueError("The existing native helpers belong to a different output")
            else:
                collected.rename(existing)
        report = {"version": version, "status": status, "source_cells": len(loaded),
                  "returned_sha256": sha256(returned).hexdigest(), "returned_bytes": len(returned),
                  "release_notebook": sha256(source).hexdigest(), "is_private": remote["is_private"],
                  "enable_internet": remote["enable_internet"], "enable_gpu": remote["enable_gpu"],
                  "enable_tpu": remote["enable_tpu"], "competition_sources": remote["competition_sources"],
                  "compiled_helpers_in_output": helpers, "output": result}
        saved.replace(destination / "submission.parquet")
        if retain_notebook:
            (pulled / file).replace(destination / "returned.ipynb")
        (work / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        (work / "report.json").replace(destination / "hosted.json")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("version", type=int)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--wait-seconds", type=int, default=900)
    parser.add_argument("--retain-notebook", action="store_true",
                        help="Keep the verified private version as returned.ipynb in the evidence directory.")
    parser.add_argument("--retain-helpers", action="store_true",
                        help="Keep the version's ELF outputs for an independent native replay.")
    args = parser.parse_args()
    api = KaggleApi()
    api.authenticate()
    print(json.dumps(check(api, args.bundle, args.version, args.evidence, args.wait_seconds,
                           retain_notebook=args.retain_notebook, retain_helpers=args.retain_helpers), indent=2))
