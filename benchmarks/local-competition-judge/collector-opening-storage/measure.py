"""Measure the collector's two materialization modes on a verified Ubuntu regrade."""

import hashlib
import io
import json
from pathlib import Path
import platform
import shlex
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import monotonic


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def inventory(folder):
    return {p.relative_to(folder).as_posix(): [p.stat().st_size, digest(p)]
            for p in sorted(folder.rglob("*")) if p.is_file()}


def disk(path):
    return int(subprocess.check_output(["du", "-s", "--block-size=1", path], text=True).split()[0])


def worker(kit):
    with TemporaryDirectory(prefix="sdcp-collector-storage-") as folder:
        root = Path(folder)
        with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as package:
            for member in package:
                if not member.isfile():
                    raise ValueError("Expected a package of regular source files")
                package.extract(member, root, filter="data")
        pins = read(root / "manifest.json")
        for name, expected in pins["files"].items():
            if digest(root / name) != expected:
                raise ValueError(f"Changed registered input {name}")
        sys.path.insert(0, str(root / "collector"))
        from collect_hosted_judge import opening_sharer, unpack_panel

        archive = root / "judge-evidence.tar.gz"
        archive_bytes = disk(archive)
        build = read(root / "build.json")
        sharer = opening_sharer(root / "private.ipynb", build)
        if sharer is None:
            raise ValueError("The selected archive lacks the pinned recorder helper")
        footprint, prior = {}, None
        for name, share in (("ordinary", None), ("shared", sharer)):
            mode = root / name
            mode.mkdir()
            panel = mode / "panel"
            started = monotonic()
            measured = unpack_panel(archive, panel, share)
            elapsed = monotonic() - started
            files = inventory(panel)
            if prior is None:
                prior = files
            elif files != prior:
                raise ValueError("The storage mode changed a path, size or byte")
            reproduced = mode / "regrade.json"
            audit = root / "audit"
            subprocess.run([sys.executable, "-B", audit / "audit_local.py", panel, kit,
                            audit / "runner/practice_notebook.py", reproduced], check=True, stdout=subprocess.DEVNULL)
            if (reproduced.read_bytes() != (panel / "audit.json").read_bytes()
                    or digest(reproduced) != pins["audit_sha256"]
                    or digest(panel / "judge.json") != pins["report_sha256"]):
                raise ValueError(f"{name} changed the independently regraded score or audit")
            size = disk(panel)
            footprint[name] = dict(files=len(files), logical_bytes=sum(row[0] for row in files.values()),
                allocated_panel_bytes=size, allocated_panel_and_archive_bytes=size + archive_bytes,
                materialization_seconds=elapsed, audit_sha256=digest(reproduced))
            if measured is not None:
                footprint[name]["opening_storage"] = measured
        if digest(archive) != pins["files"][archive.name] or disk(archive) != archive_bytes:
            raise ValueError("The original compressed archive changed")
        report = read(root / "shared/panel/judge.json")
        witness = read(root / "shared/regrade.json")
        print(json.dumps(dict(numbered=pins["numbered"], platform=platform.platform(), python=platform.python_version(),
            filesystem=subprocess.check_output(["findmnt", "-T", root, "-n", "-o", "FSTYPE"], text=True).strip(),
            archive_sha256=digest(archive), archive_allocated_bytes=archive_bytes, report_sha256=pins["report_sha256"],
            audit_sha256=pins["audit_sha256"], complete_games=witness["games"], input_receipts=witness["confirmed_input_receipts"],
            opening_pictures=witness["checked_opening_frames"], panel_paths_and_bytes_match=True,
            score_bounds={rule: values["practice_bounds"] for rule, values in report["scenarios"].items()},
            modes=footprint)))


def measure(case, output, host, python, kit):
    repo = Path.cwd()
    scoring = repo / "experiments/kaggle_scoring"
    sys.path.insert(0, str(scoring))
    from build_hosted_judge import payload_files

    build_path = case / "build.json"
    build = read(build_path)
    book = case / "private" / read(case / "private/kernel-metadata.json")["code_file"]
    sources = payload_files(book, build)
    hosted = case / "hosted"
    verified = read(hosted / "verification.json")
    archive = hosted / "outputs/judge-evidence.tar.gz"
    request = read(case / "private-request.json")
    if (verified["kernel"] != f"{request['kernel']}/{request['version']}" or verified["status"] != "COMPLETE"
            or verified["archive_sha256"] != digest(archive)):
        raise ValueError("The requested archive differs from the verified numbered run")
    source = {f"audit/{name}": body for name, body in sources.items() if name.startswith("runner/") or name in (
        "audit_local.py", "local_judge.py", "judge_schedule.py", "judge-registration.json", "judge-camera-sources.json")}
    source.update({f"collector/{name}": (scoring / name).read_bytes() for name in (
        "collect_hosted_judge.py", "build_hosted_judge.py", "local_judge.py", "judge_schedule.py")})
    source.update({"private.ipynb": book.read_bytes(), "build.json": build_path.read_bytes()})
    pins = dict(numbered=verified["kernel"], report_sha256=verified["report_sha256"], audit_sha256=digest(hosted / "panel/audit.json"),
                files={name: hashlib.sha256(data).hexdigest() for name, data in source.items()})
    pins["files"][archive.name] = verified["archive_sha256"]
    source["manifest.json"] = json.dumps(pins).encode()
    launch = shlex.join([python, "-B", "-c", Path(__file__).read_text(), "--worker", kit])
    with subprocess.Popen(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", host, launch],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdin, mode="w|") as package:
            for name, data in source.items():
                member = tarfile.TarInfo(name)
                member.size = len(data)
                package.addfile(member, io.BytesIO(data))
            package.add(archive, arcname=archive.name, recursive=False)
        process.stdin.close()
        result = json.load(process.stdout)
        if process.wait() != 0:
            raise RuntimeError("The staged Ubuntu collector or original regrade failed")
    if (result["numbered"] != pins["numbered"] or result["archive_sha256"] != pins["files"][archive.name]
            or result["audit_sha256"] != pins["audit_sha256"] or result["report_sha256"] != pins["report_sha256"]
            or result["filesystem"] != "ext4" or result["complete_games"] != 16 or not result["panel_paths_and_bytes_match"]):
        raise ValueError("The Ubuntu measurements do not identify the exact numbered archive")
    result["collector_sha256"] = pins["files"]["collector/collect_hosted_judge.py"]
    with output.open("x") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print(result["numbered"], {name: row["allocated_panel_bytes"] for name, row in result["modes"].items()})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(sys.argv[2])
    else:
        case, output, host, python, kit = sys.argv[1:]
        measure(Path(case).resolve(), Path(output).resolve(), host, python, kit)
