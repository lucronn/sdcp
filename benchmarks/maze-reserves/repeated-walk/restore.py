"""Fetch one first-game pair, replay both notebooks and compare the published scorecard."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from score import HERE, QUAL, score


def read(path):
    return json.loads(path.read_bytes())


def checked(path, expected):
    with path.open("rb") as stream:
        actual = file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"Unexpected contents in {path}")


def restore(host, case, assets, work, packages=None):
    study = HERE / ("mac-study.json" if host == "mac" else "study.json")
    config = read(study)
    if case not in config["days"]:
        raise ValueError(f"No registered {host} clock for {case}")
    label = f"{host}-{case}"
    archives = read(HERE / "archives.json")
    sources = archives["pairs"][label]
    assets.mkdir(parents=True, exist_ok=True)
    for name in set(sources.values()):
        pin = archives["files"][name]
        path = assets / name
        if not path.exists():
            subprocess.run(["gh", "release", "download", pin["release"], "--repo", "lucronn/sdcp",
                            "--pattern", name, "--dir", assets], check=True)
        checked(path, pin["sha256"])
        if path.stat().st_size != pin["bytes"]:
            raise ValueError(f"Unexpected length for {name}")
    work.mkdir(parents=True)
    if packages:
        (work / "packages").symlink_to(packages.resolve(), target_is_directory=True)
    with tarfile.open(assets / sources["practice-records.tar.gz"]) as archive:
        archive.extractall(work / "games", filter="data")
    kit_files = read(HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    for role in ("parent", "trial"):
        native_args = [work, case, role, "--study", study]
        if not packages:
            subprocess.run([sys.executable, QUAL / "native.py", "stage", *native_args], check=True)
        package = work / "packages" / role
        pin = read(HERE / config["pins"][role])
        checked(package / "sdcp-contest.ipynb", pin["notebook"])
        checked(package / "practice-source.tar.gz", pin["source"])
        for name, digest in kit_files.items():
            checked(package / "kit" / name, digest)
        game = work / "games" / role
        (game / "decisions.zst").symlink_to((assets / sources[role + "-decisions.zst"]).resolve())
        subprocess.run([sys.executable, QUAL / "native.py", "audit", *native_args], check=True)
        fresh = work / "records" / role
        if read(game / "audit.json") != read(fresh / "audit.json"):
            raise ValueError(f"{role} did not reproduce the original audit")
        for name in ("turns.jsonl.gz", "gga_run_details.json"):
            (fresh / name).symlink_to(game / name)
    result = score(work, case, study)
    if result != read(HERE / (label + ".json")):
        raise ValueError("Restored pictures or score differ from the published comparison")
    evidence = work / "evidence"
    evidence.mkdir(exist_ok=True)
    (evidence / "score.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("case")
    cli.add_argument("assets", type=Path)
    cli.add_argument("work", type=Path)
    cli.add_argument("--packages", type=Path, help="Reuse two previously staged release packages")
    args = cli.parse_args()
    pair = restore(args.host, args.case, args.assets.resolve(), args.work.resolve(), args.packages)
    print(pair["date"], pair["eligible"], pair["trial_minus_selected"])
