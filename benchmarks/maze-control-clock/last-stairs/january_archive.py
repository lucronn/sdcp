"""Store the January challenger's new JPEGs and restore the shared pictures from the release."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import shutil
import subprocess

from trial import digest

RECEIPTS = ("turns.jsonl", "last-pair.json", "practice.json", "gga_run_details.json", "submission.parquet")


def picture_names(folder):
    with (folder / "turns.jsonl").open() as log:
        keys = {json.loads(line)["image_sha256"] for line in log}
    keys.update(key for _, key in json.loads((folder / "last-pair.json").read_bytes()))
    if not keys or any(not isinstance(k, str) or re.fullmatch("[0-9a-f]{64}", k) is None for k in keys):
        raise ValueError("Invalid camera hashes in the original receipts")
    return {key + ".jpg" for key in keys}


def pack(baseline, trial, output, *, folder_name="january-trial"):
    names = picture_names(trial)
    images = trial / "decision-pictures"
    if {p.name for p in images.iterdir()} != names:
        raise ValueError("The January camera contains missing or unreferenced pictures")
    shared = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        root = Path(temp)
        delta = root / folder_name
        extra = delta / "decision-pictures"
        extra.mkdir(parents=True)
        for name in RECEIPTS:
            shutil.copyfile(trial / name, delta / name)
        for name in sorted(names):
            picture = images / name
            if digest(picture) != name[:-4]:
                raise ValueError(f"Changed challenger photo {name}")
            reference = baseline / "decision-pictures" / name
            if reference.exists():
                if digest(reference) != name[:-4]:
                    raise ValueError(f"Changed released photo {name}")
                shared += 1
            else:
                shutil.copyfile(picture, extra / name)
        packed = root / "camera.tar.zst"
        subprocess.run(["tar", "--zstd", "-cf", packed, "-C", root, folder_name], check=True)
        packed.replace(output)
    return {"referenced": len(names), "shared": shared, "new": len(names) - shared,
            "bytes": output.stat().st_size, "sha256": digest(output)}


def restore(baseline, delta):
    photos = delta / "decision-pictures"
    required = picture_names(delta)
    if any(p.name not in required for p in photos.iterdir()):
        raise ValueError("Unexpected picture in the January delta")
    for name in required:
        target = photos / name
        source = target if target.exists() else baseline / "decision-pictures" / name
        if digest(source) != name[:-4]:
            raise ValueError(f"Missing or changed picture {name}")
        if source != target:
            target.hardlink_to(source)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("trial", type=Path)
    cli.add_argument("--pack", type=Path, help="Write a delta from a complete challenger camera")
    args = cli.parse_args()
    if args.pack:
        print(json.dumps(pack(args.baseline, args.trial, args.pack), indent=2))
    else:
        restore(args.baseline, args.trial)
