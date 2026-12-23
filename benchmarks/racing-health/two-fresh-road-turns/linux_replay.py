"""Benchmark both frozen notebooks on one Linux host with the same two original races."""

import json
import os
import platform
from argparse import ArgumentParser
from pathlib import Path

from experiment import HERE, PARENT, PRIOR, read
from prepare import fetch, stage
from race_archives import unpack_archive
from speed_notebook import build
from speed_replay import benchmark, signature


def profile(root):
    base = root / "base"
    stage(base, notebook_release=read(PARENT / "release.json"))
    builds = build(base, root / "pins")
    assert builds == read(HERE / "speed-builds.json")
    inputs = root / "captures"
    inputs.mkdir()
    manifest = read(PRIOR / "archives.json")
    choices = read(PRIOR / "results.json")["selected"]
    for case in ("camera-target", "camera-clean"):
        group, name = choices[case].split("/")
        entry = manifest[group][name]
        archive = root / entry["asset"]
        archive.write_bytes(
            fetch(
                "https://github.com/lucronn/sdcp/releases/download/racing-held-escape/"
                + entry["asset"]
            )
        )
        unpack_archive(entry, archive, inputs / case)
    result = benchmark(inputs, root / "pins", base / "kit")
    assert signature(result["rounds"][0]["original"]) == signature(
        read(HERE / "timings.json")["rounds"][0]["original"]
    )
    out = root / "evidence"
    out.mkdir()
    (out / "timings.json").write_text(json.dumps(result, separators=(",", ":")) + "\n")
    host = {
        "case": "profile-search",
        "os": platform.system(),
        "machine": platform.machine(),
        "run": os.environ.get("GITHUB_RUN_ID"),
        "stage": read(base / "stage.json"),
        "builds": builds,
    }
    (out / "host.json").write_text(json.dumps(host, indent=2) + "\n")
    print(result["summary"], flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    profile(p.parse_args().root.resolve())
