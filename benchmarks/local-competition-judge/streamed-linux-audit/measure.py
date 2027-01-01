"""Measure a Linux regrade's allocated scratch just before its camera referee starts."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


def digest(path):
    with path.open("rb") as incoming:
        return hashlib.file_digest(incoming, "sha256").hexdigest()


def scratch_snapshot(root, panel):
    unique_blocks = {}
    for path in (root, *root.rglob("*")):
        info = path.lstat()
        unique_blocks[(info.st_dev, info.st_ino)] = info.st_blocks * 512
    files = {p.relative_to(panel).as_posix(): digest(p) for p in panel.rglob("*") if p.is_file()}
    manifest = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    archive = root / "judge-evidence.tar.gz"
    return dict(allocated_scratch_bytes=sum(unique_blocks.values()), panel_files=len(files),
                panel_manifest_sha256=hashlib.sha256(manifest).hexdigest(),
                allocated_archive_bytes=archive.stat().st_blocks * 512 if archive.exists() else 0)


def measure_worker(kit, implementation):
    snapshots = []

    def inspect_referee(event, args):
        if event == "subprocess.Popen":
            argv = args[1]
            if isinstance(argv, (list, tuple)) and len(argv) > 3 and Path(argv[2]).name == "audit_local.py":
                snapshots.append(scratch_snapshot(Path(argv[2]).parent, Path(argv[3])))

    sys.addaudithook(inspect_referee)
    namespace = {"__name__": "measured_audit", "__file__": "audit_on_linux.py"}
    exec(compile(implementation, "audit_on_linux.py", "exec"), namespace)
    result = namespace["check_archive"](sys.stdin.buffer, Path(kit))
    if len(snapshots) != 1 or result["platform"] != "Linux":
        raise ValueError("Expected one complete Linux camera regrade")
    return dict(worker_sha256=hashlib.sha256(implementation.encode()).hexdigest(),
                scratch=snapshots[0], result=result)


def run_worker(args, implementation):
    scoring = Path.cwd() / "experiments/kaggle_scoring"
    sys.path.insert(0, str(scoring / "selected_player"))
    from audit_on_linux import package_case

    launch = shlex.join([args.python, "-B", "-c", Path(__file__).read_text(), "--worker", args.kit,
                         implementation.read_text()])
    with tempfile.TemporaryFile() as response:
        with subprocess.Popen(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", args.host, launch],
                              stdin=subprocess.PIPE, stdout=response) as process:
            try:
                pins = package_case(args.case, process.stdin)
            finally:
                process.stdin.close()
            if process.wait():
                raise RuntimeError("The Linux camera regrade failed")
        response.seek(0)
        measured = json.load(response)
    result = measured["result"]
    if (result["kernel"] != pins["kernel"] or result["audit_sha256"] != pins["audit_sha256"]
            or result["archive_sha256"] != pins["archive_sha256"]
            or result["regrade"]["report_sha256"] != pins["report_sha256"]
            or result["regrade"]["notebook_sha256"] != pins["player_sha256"]
            or measured["worker_sha256"] != digest(implementation)):
        raise ValueError("The measured worker or Linux regrade differs from the numbered evidence")
    return measured


def measure(args):
    ordinary, streamed = (run_worker(args, path) for path in (args.original, args.streamed))
    a, b = (run["scratch"] for run in (ordinary, streamed))
    saving = a["allocated_scratch_bytes"] - b["allocated_scratch_bytes"]
    if (ordinary["result"] != streamed["result"] or b["allocated_archive_bytes"] != 0
            or not 0 < saving == a["allocated_archive_bytes"]
            or a["panel_files"] != b["panel_files"] or a["panel_manifest_sha256"] != b["panel_manifest_sha256"]):
        raise ValueError("Scratch allocation or panel contents differ beyond the redundant archive")
    out = dict(scratch_bytes_saved=saving, scope="Allocated temporary filesystem blocks immediately before regrading",
               original=dict(worker_sha256=ordinary["worker_sha256"], **a),
               streamed=dict(worker_sha256=streamed["worker_sha256"], **b), regrade=streamed["result"])
    with args.output.open("x") as output:
        json.dump(out, output, indent=2, allow_nan=False)
        output.write("\n")
    print(out["regrade"]["kernel"], saving, "bytes saved", a["panel_files"], "matching panel files")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        print(json.dumps(measure_worker(*sys.argv[2:])))
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        for name in ("case", "original", "streamed", "output"):
            cli.add_argument(name, type=Path)
        for name in ("host", "python", "kit"):
            cli.add_argument("--" + name, required=True)
        measure(cli.parse_args())
