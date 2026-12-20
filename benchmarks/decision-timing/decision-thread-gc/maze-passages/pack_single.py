"""Package the original September practice files and bind their served contestant source."""

import argparse
import json
import tarfile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

BASE = (
    "practice.json",
    "gga_run_details.json",
    "submission.parquet",
    "turns.jsonl",
    "decision-timings.jsonl",
    "best.json",
    "best.jpg",
    "notebook/listening.json",
    "notebook/server.log",
    "notebook/decision-gc.jsonl",
)


def pack(raw, book, output, exit_file):
    source = book.read_bytes()
    digest = sha256(source).hexdigest()
    listener = json.loads((raw / "notebook/listening.json").read_bytes())
    assert listener["notebook_sha256"] == digest
    mods = {}
    for cell in json.loads(source)["cells"]:
        text = "".join(cell["source"])
        if text.startswith("%%writefile "):
            header, body = text.split("\n", 1)
            name = header.removeprefix("%%writefile ")
            assert (
                Path(name).name == name
                and (raw / "notebook" / name).read_bytes() == body.encode()
            )
            mods[name] = sha256(body.encode()).hexdigest()
    proof = {
        "notebook": digest,
        "modules": mods,
        "exit": json.loads(exit_file.read_bytes()),
        "files": {n: sha256((raw / n).read_bytes()).hexdigest() for n in BASE},
    }
    with TemporaryDirectory() as tmp:
        manifest = Path(tmp) / "manifest.json"
        manifest.write_text(json.dumps(proof, indent=2) + "\n")
        with tarfile.open(output, "x:gz") as archive:
            for name in BASE:
                archive.add(raw / name, arcname=name)
            archive.add(manifest, arcname="manifest.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "book", "output", "exit_file"):
        p.add_argument(name, type=Path)
    pack(**vars(p.parse_args()))
