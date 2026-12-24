"""Download one registered host and study, then reconstruct the original clock joins."""
from argparse import ArgumentParser
from pathlib import Path
import json
import shutil
from urllib.request import urlopen

from check import audit
from record import HERE, MAZE, read, stage_notebook
from pack_pair import digest


def restore(stage, output, host, experiment, *, downloads=None):
    receipt = read(HERE / "archives.json")[host][experiment]
    if not stage.is_dir():
        stage_notebook(stage.resolve(), notebook_release=read(MAZE / "release.json"))
    output.mkdir(exist_ok=True, parents=True)
    (output / "host.json").write_text(json.dumps(receipt["host"], indent=2) + "\n")
    for board, manifest in receipt["archives"].items():
        archive = output / manifest["asset"]
        if not archive.exists():
            partial = archive.with_suffix(".part")
            if downloads:
                shutil.copyfile(downloads / archive.name, partial)
            else:
                with urlopen(manifest["url"], timeout=120) as source, partial.open("wb") as dest:
                    shutil.copyfileobj(source, dest)
            if digest(partial) != manifest["sha256"]:
                raise ValueError(f"Unexpected download for {board}")
            partial.replace(archive)
        (output / (board + "-archive.json")).write_text(json.dumps(manifest, indent=2) + "\n")
    recovered = audit(stage.resolve(), output, early_readers=experiment == "comparison")
    if recovered != read(HERE / f"{host}-{experiment}.json"):
        raise ValueError("Local reconstruction differs from the published turns or clocks")
    return recovered


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("stage", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("host", choices=("mac", "ubuntu"))
    cli.add_argument("experiment", choices=("capture", "comparison"))
    cli.add_argument("--downloads", type=Path, help="Use previously downloaded archive files")
    args = cli.parse_args()
    recovered = restore(args.stage, args.output, args.host, args.experiment, downloads=args.downloads)
    print(f"Verified {len(recovered['boards'])} original pairs on {recovered['host']}")
