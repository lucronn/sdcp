"""Verify and replay a published paired maze clock in a fresh working directory."""
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from camera_delta import materialize

def read(path):
    return json.loads(path.read_bytes())


def checked(path, expected):
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Unexpected contents in {path}")


def fetch(name, pin, assets):
    if not name or Path(name).name != name or name in (".", ".."):
        raise ValueError("Expected a single release asset name")
    path = assets / name
    if not path.exists():
        subprocess.run(["gh", "release", "download", pin["release"], "--repo", "lucronn/sdcp",
                        "--pattern", name, "--dir", assets], check=True)
    return path


def restore_member(name, archives, assets):
    files = archives["files"]
    virtual = archives.get("virtual", {}).get(name)
    if not virtual:
        pin = files[name]
        path = fetch(name, pin, assets)
        checked(path, pin["sha256"])
        if path.stat().st_size != pin["bytes"]:
            raise ValueError(f"Unexpected length for {name}")
        return path
    if Path(name).name != name or name in ("", ".", "..", virtual["reference"], virtual["patch"]):
        raise ValueError("Invalid reconstructed camera name")
    reference, delta = (fetch(virtual[k], files[virtual[k]], assets) for k in ("reference", "patch"))
    path = assets / name
    materialize(path, virtual, reference, delta, files)
    return path


def restore_pair(host, case, assets, work, packages, *, study_dir, qualification, scorer, archive_index=None):
    study = study_dir / ("mac-study.json" if host == "mac" else "study.json")
    config = read(study)
    if case not in config["days"]:
        raise ValueError(f"No registered {host} clock for {case}")
    label = f"{host}-{case}"
    if archive_index is None:
        compact = study_dir / "compact-archives.json"
        archives = read(compact) if compact.is_file() else {}
        if label not in archives.get("pairs", {}):
            archives = read(study_dir / "archives.json")
    else:
        archives = read(archive_index)
    sources = archives["pairs"][label]
    assets.mkdir(parents=True, exist_ok=True)
    for name in set(sources.values()):
        restore_member(name, archives, assets)
    work.mkdir(parents=True)
    if packages:
        (work / "packages").symlink_to(packages.resolve(), target_is_directory=True)
    with tarfile.open(assets / sources["practice-records.tar.gz"]) as archive:
        archive.extractall(work / "games", filter="data")
    kit_files = read(study_dir.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    for role in ("parent", "trial"):
        native_args = [work, case, role, "--study", study]
        if not packages:
            subprocess.run([sys.executable, qualification / "native.py", "stage", *native_args], check=True)
        package = work / "packages" / role
        pin = read(study_dir / config["pins"][role])
        checked(package / "sdcp-contest.ipynb", pin["notebook"])
        checked(package / "practice-source.tar.gz", pin["source"])
        for name, digest in kit_files.items():
            checked(package / "kit" / name, digest)
        game = work / "games" / role
        (game / "decisions.zst").symlink_to((assets / sources[role + "-decisions.zst"]).resolve())
        subprocess.run([sys.executable, qualification / "native.py", "audit", *native_args], check=True)
        fresh = work / "records" / role
        if read(game / "audit.json") != read(fresh / "audit.json"):
            raise ValueError(f"{role} did not reproduce the original audit")
        for name in ("turns.jsonl.gz", "gga_run_details.json"):
            (fresh / name).symlink_to(game / name)
    result = scorer(work, case, study)
    if result != read(study_dir / (label + ".json")):
        raise ValueError("Restored pictures or score differ from the published comparison")
    evidence = work / "evidence"
    evidence.mkdir(exist_ok=True)
    (evidence / "score.json").write_text(json.dumps(result, indent=2) + "\n")
    return result
