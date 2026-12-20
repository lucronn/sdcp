"""Keep original contest receipts and bind the participant's files to its frozen notebook."""

import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def pack(raw, book, output, role, identities, archive_script, binding_script, launcher):
    args = [sys.executable, archive_script, raw, output, role, "--identities", identities]
    subprocess.run(args, check=True)
    ids = json.loads(identities.read_bytes())
    with TemporaryDirectory() as temporary:
        frozen = dict(candidate=ids[role], candidate_agent=ids[role + "_agent"])
        if role == "candidate":
            frozen["module"] = ids["module"]
        reference = Path(temporary) / "identity.json"
        reference.write_text(json.dumps(frozen))
        runpy.run_path(str(binding_script))["bind"](book, raw, reference, output / "participant.json")
    shutil.copyfile(raw / "notebook/server.log", output / "server.log")
    practice = json.loads((raw / "practice.json").read_bytes())
    clocks = {}
    for ep in practice["episodes"]:
        source = raw / ep["evidence_directory"] / "decision-timings.jsonl"
        clocks[ep["game"]] = [json.loads(line) for line in source.read_bytes().splitlines()]
    (output / "clocks.json.gz").write_bytes(gzip.compress(json.dumps(clocks, separators=(",", ":")).encode(), mtime=0))
    machine = {"practice_runner_sha256": sha256(launcher.read_bytes()).hexdigest(),
               "compiled_helpers": sorted(p.name for p in (raw / "notebook").glob("*.so"))}
    (output / "runtime.json").write_text(json.dumps(machine, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("raw", "book", "output"):
        parser.add_argument(field, type=Path)
    parser.add_argument("role", choices=("selected", "candidate"))
    for field in ("identities", "archive-script", "binding-script", "launcher"):
        parser.add_argument("--" + field, type=Path, required=True)
    pack(**vars(parser.parse_args()))
