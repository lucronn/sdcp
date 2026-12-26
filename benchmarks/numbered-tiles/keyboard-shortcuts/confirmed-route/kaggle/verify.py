"""Restore the measured returned circuit from the published candidate and changed records."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
SAVES = STUDY.parents[2] / "submission-output/kaggle-save"
sys.path.insert(0, str(SAVES))
from recheck_circuit import compare, verify_notebooks
from run_save import check_output


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(book, baseline_archive):
    pins = read(STUDY / "archives.json")["files"]
    if digest(baseline_archive) != pins["mac-candidate-stock.tar.gz"]["sha256"]:
        raise ValueError("Wrong reference circuit")
    pkg, hosted = read(STUDY / "package.json"), read(HERE / "hosted.json")
    verify_notebooks(book, None, pkg, hosted)
    if check_output(HERE / "save-output.parquet") != hosted["output"]:
        raise ValueError("Ordinary-save output differs from the Kaggle receipt")
    previous = read(SAVES / "packed-native/helpers.json")["helpers"]
    helpers = read(HERE / "helpers.json")
    if (sorted(helpers["helpers"]) != pkg["native_helpers"] or
            sorted(k for k, v in helpers["helpers"].items() if previous.get(k) == v) != helpers["byte_identical_to_previous"]):
        raise ValueError("Native helper identities disagree")
    patch = HERE / "returned-changes.tar.gz"
    files = read(HERE / "files.json")
    if digest(patch) != files["archive_sha256"]:
        raise ValueError("The returned records differ from their digest")
    with TemporaryDirectory() as temp:
        initial = Path(temp) / "initial"
        restored = Path(temp) / "restored"
        with tarfile.open(baseline_archive) as raw:
            raw.extractall(initial, filter="data")
        shutil.copytree(initial / "current", restored)
        with tarfile.open(patch) as delta:
            members = [m for m in delta.getmembers() if m.isfile()]
            if {m.name for m in members} != files["changed"].keys():
                raise ValueError("Different changed records")
            delta.extractall(restored, members=members, filter="data")
        for name in files["removed"]:
            path = (restored / name).resolve()
            if not path.is_relative_to(restored):
                raise ValueError("Invalid record name")
            path.unlink()
        actual = {p.relative_to(restored).as_posix(): digest(p) for p in restored.rglob("*") if p.is_file()}
        if actual != files["files"]:
            raise ValueError("The reconstructed record tree differs from the measured files")
        result = compare(pkg, hosted, initial / "current", restored)
    if result != read(HERE / "replay.json"):
        raise ValueError("Different game outcomes")
    return {name: [r["matching_controls"], r["matching_pictures"], r["matching_acknowledgments"]]
            for name, r in result.items()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("notebook", type=Path)
    cli.add_argument("baseline_archive", type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(args.notebook, args.baseline_archive), indent=2))
