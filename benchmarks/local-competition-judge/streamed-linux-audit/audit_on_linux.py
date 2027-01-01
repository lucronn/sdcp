"""Regrade a numbered GPU panel on a Linux judge using the released camera referee."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_bytes())


class HashingReader:
    def __init__(self, stream):
        self.stream = stream
        self.sha256 = hashlib.sha256()

    def read(self, size):
        data = self.stream.read(size)
        self.sha256.update(data)
        return data


def unpack_evidence(stream, destination):
    reader = HashingReader(stream)
    with tarfile.open(fileobj=reader, mode="r|gz") as data:
        data.extractall(destination, filter="data")
    # tar can finish at its end marker before consuming all compressed padding.
    while reader.read(1024 * 1024):
        pass
    return reader.sha256.hexdigest()


def check_archive(incoming, kit):
    with tempfile.TemporaryDirectory(prefix="sdcp-ranked-audit-") as temp:
        folder = Path(temp).resolve()
        archive_sha256 = None
        with tarfile.open(fileobj=incoming, mode="r|") as package:
            for member in package:
                if not member.isfile() or not (folder / member.name).resolve().is_relative_to(folder):
                    raise ValueError("Unexpected source package member")
                if member.name == "judge-evidence.tar.gz":
                    if archive_sha256 is not None:
                        raise ValueError("Duplicate numbered evidence archive")
                    with package.extractfile(member) as stream:
                        archive_sha256 = unpack_evidence(stream, folder / "evidence")
                else:
                    package.extract(member, folder, filter="data")
        pins = load(folder / "manifest.json")
        for name, checksum in pins["source_files"].items():
            if digest(folder / name) != checksum:
                raise ValueError(f"Changed referee source {name}")
        if archive_sha256 is None or archive_sha256 != pins["archive_sha256"]:
            raise ValueError("The evidence archive differs from the numbered save")
        panel = folder / "evidence/panel"
        expected = {"audit.json": "audit_sha256", "judge.json": "report_sha256", "participant.ipynb": "player_sha256"}
        for name, key in expected.items():
            if digest(panel / name) != pins[key]:
                raise ValueError(f"The archived {name} differs from the numbered output")
        output = folder / "regrade.json"
        subprocess.run([sys.executable, "-B", folder / "audit_local.py", panel, kit,
                        folder / "runner/practice_notebook.py", output], check=True, stdout=subprocess.DEVNULL)
        if output.read_bytes() != (panel / "audit.json").read_bytes():
            raise ValueError("The fresh audit and the numbered audit differ")
        result = load(output)
        report = load(panel / "judge.json")
        return dict(kernel=pins["kernel"], archive_sha256=pins["archive_sha256"],
                    referee_sha256=pins["source_files"]["audit_local.py"], audit_sha256=digest(output),
                    regrade=result, platform=platform.system(), release=platform.release(),
                    machine=platform.machine(), python=platform.python_version(),
                    score_bounds={rule: values["practice_bounds"] for rule, values in report["scenarios"].items()},
                    elapsed_seconds={row["game"]: row["game_seconds"] for row in report["per_game"]})


def package_case(case, stream):
    from sources import notebook_file
    from build_hosted_judge import payload_files

    private = case / "private"
    build = load(case / "build.json")
    book = notebook_file(private, load(private / "kernel-metadata.json"))
    sources = payload_files(book, build)
    hosted = case / "hosted"
    verified = load(hosted / "verification.json")
    accepted = load(case / "private-request.json")
    evidence = hosted / "outputs/judge-evidence.tar.gz"
    if (verified["status"] != "COMPLETE" or verified["audited_games"] != 16
            or verified["kernel"] != f"{accepted['kernel']}/{accepted['version']}"
            or verified["uploaded_notebook_sha256"] != digest(book)
            or accepted["notebook_sha256"] != verified["uploaded_notebook_sha256"]
            or verified["participant_sha256"] != build["participant_sha256"]
            or verified["archive_sha256"] != digest(evidence)):
        raise ValueError("Supply verified evidence for the exact numbered GPU rehearsal")
    files = {k: v for k, v in sources.items() if k.startswith("runner/")
             or k in ("audit_local.py", "judge_schedule.py", "local_judge.py",
                      "judge-registration.json", "judge-camera-sources.json")}
    pins = dict(kernel=verified["kernel"], player_sha256=build["participant_sha256"],
                archive_sha256=verified["archive_sha256"], report_sha256=verified["report_sha256"],
                audit_sha256=digest(hosted / "outputs/audit.json"),
                source_files={key: build["files"][key] for key in files})
    files["manifest.json"] = json.dumps(pins).encode()
    with tarfile.open(fileobj=stream, mode="w|") as package:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            package.addfile(info, io.BytesIO(data))
        package.add(evidence, arcname="judge-evidence.tar.gz", recursive=False)
    return pins


def send(case, host, python, kit, output):
    from workflow import seal

    worker = shlex.join([python, "-B", "-c", Path(__file__).read_text(), "--worker", kit])
    with tempfile.TemporaryFile() as response:
        with subprocess.Popen(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host, worker],
                              stdin=subprocess.PIPE, stdout=response) as proc:
            try:
                pins = package_case(case, proc.stdin)
            finally:
                proc.stdin.close()
            if proc.wait():
                raise RuntimeError("The Linux referee did not finish successfully")
        response.seek(0)
        result = json.load(response)
    if (result["platform"] != "Linux" or result["kernel"] != pins["kernel"]
            or result["archive_sha256"] != pins["archive_sha256"] or result["audit_sha256"] != pins["audit_sha256"]
            or result["regrade"]["report_sha256"] != pins["report_sha256"]
            or result["regrade"]["notebook_sha256"] != pins["player_sha256"] or result["regrade"]["games"] != 16):
        raise ValueError("Unexpected Linux audit receipt")
    output.parent.mkdir(parents=True, exist_ok=True)
    return seal(output, result)


def wait_for_numbered_output(case):
    verification = case / "hosted/verification.json"
    history = case / "hosted/status-history.jsonl"
    while not verification.is_file():
        if history.is_file():
            with history.open() as stream:
                events = [json.loads(line) for line in stream if line.endswith("\n")]
            if events and events[-1]["status"] in {"ERROR", "CANCELED", "CANCELLED"}:
                raise RuntimeError(f"The numbered GPU rehearsal ended with {events[-1]['status']}")
        time.sleep(45)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        print(json.dumps(check_archive(sys.stdin.buffer, Path(sys.argv[2]))))
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument("case", type=Path)
        cli.add_argument("output", type=Path)
        cli.add_argument("--host", required=True)
        cli.add_argument("--python", required=True)
        cli.add_argument("--kit", required=True)
        cli.add_argument("--wait", action="store_true", help="Wait for the existing numbered rehearsal to finish")
        args = cli.parse_args()
        if args.wait:
            wait_for_numbered_output(args.case.resolve())
        result = send(args.case.resolve(), args.host, args.python, args.kit, args.output.resolve())
        print(result["kernel"], result["regrade"]["games"], "games", result["audit_sha256"])
