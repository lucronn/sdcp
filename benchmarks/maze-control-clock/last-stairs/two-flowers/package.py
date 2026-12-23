"""Package the verified contestant source over the selected release's exact inventory."""
from argparse import ArgumentParser
import gzip
from hashlib import file_digest
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def package(parent_archive, stage, dest):
    identity = json.loads((HERE / "identity.json").read_bytes())
    inputs = HERE.parents[2] / "first-person-maze/opening-bounds/stock-clock/inputs.json"
    parent = json.loads(inputs.read_bytes())
    if digest(parent_archive) != parent["source"] or digest(stage/"source/agent.py") != identity["trial"]["agent"]:
        raise ValueError("The source does not match the registered parent and contestant")
    updates = {"agent.py":stage/"source/agent.py", "tests/test_deadline.py":HERE.parent/"test_deadline.py",
               "tests/test_flower_pair.py":HERE/"test_flower_pair.py"}
    dest.mkdir(parents=True,exist_ok=True)
    archive = dest / "practice-source.tar.gz"
    with TemporaryDirectory(dir=dest) as scratch:
        work = Path(scratch)
        output = work / archive.name
        with tarfile.open(parent_archive) as old, output.open("wb") as stream:
            listed = {item.name:item for item in old if item.isfile()}
            if set(updates) & listed.keys() != {"agent.py"}:
                raise ValueError("Unexpected parent test inventory")
            with gzip.GzipFile(filename="",mode="wb",fileobj=stream,mtime=0) as zipped:
                with tarfile.open(mode="w|",fileobj=zipped) as result:
                    for name in sorted(listed.keys() | updates.keys()):
                        data = updates[name].read_bytes() if name in updates else old.extractfile(listed[name]).read()
                        item = tarfile.TarInfo(name)
                        item.size = len(data)
                        item.mode = listed[name].mode if name in listed else 0o644
                        result.addfile(item,BytesIO(data))
        installed = work / "source"
        with tarfile.open(output) as tar:
            tar.extractall(installed,filter="data")
        notebook = work / "sdcp-contest.ipynb"
        subprocess.run([sys.executable,"build_submission.py",notebook],cwd=installed,check=True)
        if digest(notebook) != identity["trial"]["notebook"]:
            raise ValueError("The packaged source did not reproduce the frozen notebook")
        cell, = (c for c in json.loads(notebook.read_bytes())["cells"] if c["id"] == "native-helpers")
        subprocess.run([sys.executable,"-c","".join(cell["source"])+"\nassert all(results.values())"],
                       cwd=installed,check=True)
        log = work / "installed-tests.log"
        with log.open("w") as stream:
            subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],cwd=installed,check=True,
                           env={**os.environ,"PYTHONPATH":str((stage/"kit").resolve())},
                           stdout=stream,stderr=stream)
        text = log.read_text()
        if "Ran 705 tests in " not in text or "skipped" in text or not text.rstrip().endswith("OK"):
            raise ValueError("The distributed suite is incomplete")
        output.replace(archive)
        log.replace(dest/log.name)
        notebook.replace(dest/notebook.name)
    return {"parent_source": parent["source"], "source": digest(archive), "bytes": archive.stat().st_size,
            "notebook": identity["trial"]["notebook"], "installed_tests": 705,
            "changed_files": sorted(updates)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("parent_archive","trial_stage","output"):
        cli.add_argument(arg,type=Path)
    args = cli.parse_args()
    print(json.dumps(package(args.parent_archive.resolve(),args.trial_stage.resolve(),args.output.resolve()),indent=2))
