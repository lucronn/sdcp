"""Rebuild the three-host results from the published recordings and organizer files."""
import argparse
import ast
import base64
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import tarfile

from review import GAMES, HERE, read, require, review


def frozen_player(folder, release, kernel, host):
    require(host["version"] == kernel["version"] and host["is_private"] and not host["enable_internet"]
            and not host["enable_gpu"] and not host["enable_tpu"] and
            host["competition_sources"] == ["generalist-gaming-agent"] and not host["dataset_sources"]
            and not host["model_sources"] and not host["kernel_sources"], "Unexpected hosted practice settings")
    wrapper = (folder / "public-practice.ipynb").read_bytes()
    require(sha256(wrapper).hexdigest() == kernel["practice_wrapper"], "Practice wrapper digest differs")
    cell, = json.loads(wrapper)["cells"]
    code = "".join(cell["source"])
    require(sha256(code.encode()).hexdigest() == host["code_sha256"], "Kaggle's recorded source digest differs")
    assignment, = [stmt for stmt in ast.parse(code).body if isinstance(stmt, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "files" for t in stmt.targets)]
    packed = ast.literal_eval(assignment.value)
    def unpack(name):
        return gzip.decompress(base64.b64decode(packed[name], validate=True))
    entrant = unpack("entrant.ipynb")
    require(entrant == (release / "sdcp-contest.ipynb").read_bytes() and sha256(entrant).hexdigest() == kernel["notebook"],
            "Embedded contestant differs from the public release")
    source = (release / "practice-source.tar.gz").read_bytes()
    runtime = unpack("runtime.tar")
    require(sha256(runtime).hexdigest() == kernel["runtime"] and sha256(source).hexdigest() == kernel["source"],
            "Practice source digest differs")
    with tarfile.open(fileobj=BytesIO(source)) as original, tarfile.open(fileobj=BytesIO(runtime)) as embedded:
        expected = {m.name for m in original.getmembers() if m.isfile()
                    and (len(Path(m.name).parts) == 1 or Path(m.name).parts[0] == "practice_assets")}
        require(expected == set(embedded.getnames()), "Practice runtime has different members")
        for name in expected:
            require(original.extractfile(name).read() == embedded.extractfile(name).read(), "Changed runtime file: " + name)
    pins = json.loads(unpack("pins.json"))
    require(pins["files"] == read(HERE.parent / "public-roster/hosted-linux/inputs.json")["files"],
            "Public kit pins differ")
    for name in ("notebook", "source", "agent", "release", "runtime"):
        require(pins[name] == kernel[name], "Practice pin differs: " + name)
    return {"entrant_cells": sum(c["cell_type"] == "code" for c in json.loads(entrant)["cells"]),
            "runtime_files": len(expected), "public_kit_files": len(pins["files"]),
            "release": kernel["release"], "notebook": kernel["notebook"]}


def compare(kaggle, native):
    output = {}
    gateway = {game["game"]: game for game in kaggle["games"]}
    for name in GAMES:
        k = gateway[name]
        records = {"kaggle": dict(seconds=k["seconds"], applied=k["applied"], drawn=k["drawn"],
                                  seed=k["seed"], qualified=k["qualifies"])}
        for architecture, details in native.items():
            row, = [r for r in details["full"]["games"] if r["game"] == name]
            records[architecture] = dict(seconds=row["game_s"], applied=row["applied_replies"],
                                         drawn=row["drawn_frames"], seed=row["seed"], qualified=not row["problems"])
        output[name] = records
    return dict(notebook=kaggle["notebook"], games=output)


def verify(folder, release):
    kernel = read(HERE / "kernel.json")
    host = read(HERE / "hosted.json")
    require(host["state"] == "COMPLETE" and host["version"] == kernel["version"], "Unverified Kaggle version")
    frozen_player(folder, release, kernel, host)
    kaggle = review(folder, kernel)
    require(kaggle == read(HERE / "kaggle.json"), "Kaggle scorecard did not reproduce")
    native = read(HERE / "linux.json")
    checker = runpy.run_path(str(HERE.parent / "public-roster/hosted-linux/check.py"))["verify_archive"]
    require(set(native) == {"x86_64", "aarch64"}, "Expected both native hosts")
    for arch, recorded in native.items():
        archive = folder / f"stock-{arch}.zip"
        require(archive.stat().st_size == recorded["artifact_bytes"], "Original stock archive size differs")
        data, _ = checker(archive, recorded["artifact_sha256"], arch, HERE / "kernel.json")
        require(all(recorded[k] == v for k, v in data.items()) and data["notebook"] == kernel["notebook"],
                f"The {arch} source or scorecard differs")
        require(data["machine"]["workflow_run"] == str(recorded["workflow"]), "Different Linux workflow")
    require(compare(kaggle, native) == read(HERE / "comparison.json"), "Three-host comparison differs")
    film = read(HERE / "film.json")
    output = (HERE / "kaggle-practice.mp4").read_bytes()
    require(len(output) == film["bytes"] and sha256(output).hexdigest() == film["sha256"], "Replay differs")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("contest_release", type=Path)
    cli.add_argument("--inputs-only", action="store_true", help="Check the archived inputs before game results exist")
    args = cli.parse_args()
    if args.inputs_only:
        print(json.dumps(frozen_player(args.originals, args.contest_release, read(args.originals / "kernel.json"),
                                      read(args.originals / "source-at-launch.json")), indent=2))
    else:
        verify(args.originals, args.contest_release)
        print("Confirmed the released player and reproduced the original game records on three hosts.")
