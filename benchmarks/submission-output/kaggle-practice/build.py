"""Build an offline Kaggle CPU notebook for the selected player's public practice."""

import argparse
import base64
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kaggle-save"))
from stage import metadata
from sync_notebook import fetch, selected_release, verify


def payload(raw):
    return base64.b64encode(gzip.compress(raw, mtime=0)).decode("ascii")


def build(output, owner):
    selected = selected_release()
    parent = selected["url"].rsplit("/", 1)[0]
    book = fetch(selected["url"])
    verify(book, selected)
    package = json.loads(fetch(parent + "/package.json"))
    source = fetch(parent + "/practice-source.tar.gz")
    if package["notebook"] != selected["notebook"] or sha256(source).hexdigest() != package["source"]:
        raise ValueError("The practice source or notebook differs from the release manifest")
    inputs = json.loads((HERE.parent / "public-roster/hosted-linux/inputs.json").read_bytes())
    pins = {**selected, "source": package["source"], "agent": package["agent"], "files": inputs["files"]}
    runtime = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(source)) as original, tarfile.open(fileobj=runtime, mode="w") as slim:
        for member in original.getmembers():
            path = Path(member.name)
            if member.isfile() and (len(path.parts) == 1 or path.parts[0] == "practice_assets"):
                slim.addfile(member, original.extractfile(member))
    pins["runtime"] = sha256(runtime.getvalue()).hexdigest()
    files = {"entrant.ipynb": book, "runtime.tar": runtime.getvalue(),
             "play.py": (HERE / "play.py").read_bytes(), "pins.json": json.dumps(pins).encode()}
    settings = metadata(owner, selected)
    suffix = selected["notebook"][:12]
    settings.update(id=f"{owner}/sdcp-public-practice-{suffix}", title=f"SDCP Public Practice {suffix}",
                    code_file="public-practice.ipynb")
    source_code = """import base64, gzip, hashlib, io, json, subprocess, sys, tarfile, tempfile
from pathlib import Path
"""
    source_code += "files = " + repr({k: payload(v) for k, v in files.items()}) + "\n"
    source_code += """with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    for filename, data in files.items():
        (work / filename).write_bytes(gzip.decompress(base64.b64decode(data)))
    pins = json.loads((work / 'pins.json').read_bytes())
    for name, expected in [('entrant.ipynb', pins['notebook']), ('runtime.tar', pins['runtime'])]:
        if hashlib.sha256((work / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Damaged release payload ' + name)
    with tarfile.open(work / 'runtime.tar') as archive:
        archive.extractall(work / 'source', filter='data')
    if hashlib.sha256((work / 'source/agent.py').read_bytes()).hexdigest() != pins['agent']:
        raise ValueError('Unexpected participant source')
    subprocess.run([sys.executable, '-u', str(work / 'play.py'), str(work), '/kaggle/working'], check=True)
"""
    notebook = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3", "language": "python"}},
        "cells": [{"id": "public-practice", "cell_type": "code", "execution_count": None,
                   "metadata": {}, "outputs": [], "source": source_code.splitlines(keepends=True)}],
    }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(notebook, indent=1) + "\n").encode()
    artifacts = {settings["code_file"]: encoded,
                 "kernel-metadata.json": (json.dumps(settings, indent=2) + "\n").encode()}
    if set(p.name for p in output.iterdir()) - artifacts.keys():
        raise ValueError("Unrecognized files in the upload directory")
    for name, data in artifacts.items():
        path = output / name
        if path.exists() and path.read_bytes() != data:
            raise ValueError(f"Different upload already in {output}. Choose a fresh directory")
        if not path.exists():
            path.write_bytes(data)
    return {"kernel": settings["id"], "release": selected["release"], "notebook": selected["notebook"],
            "source": package["source"], "runtime": pins["runtime"], "agent": package["agent"],
            "public_files": len(inputs["files"]), "native_helpers": sorted(package["native_helpers"]),
            "practice_wrapper": sha256(encoded).hexdigest()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--owner", required=True)
    args = cli.parse_args()
    print(json.dumps(build(args.output, args.owner), indent=2))
