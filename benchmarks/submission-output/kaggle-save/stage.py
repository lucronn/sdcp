"""Stage the current SDCP contest download for a private Kaggle notebook save."""

import argparse
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sync_notebook import NAME, fetch, selected_release, verify


COMPETITION = "generalist-gaming-agent"
METADATA = "kernel-metadata.json"


def metadata(owner, selection):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", owner):
        raise ValueError("Expected a single Kaggle account slug")
    suffix = selection["notebook"][:12]
    return {
        "id": f"{owner}/sdcp-contest-{suffix}",
        "title": f"SDCP Contest {suffix}",
        "code_file": NAME,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_internet": False,
        "enable_gpu": False,
        "enable_tpu": False,
        "competition_sources": [COMPETITION],
        "dataset_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }


def stage(output, owner, selection):
    settings = metadata(owner, selection)
    config = (json.dumps(settings, indent=2) + "\n").encode()
    output = Path(output).absolute()

    def verify_existing():
        if output.is_symlink() or not output.is_dir():
            raise ValueError("Expected a regular upload directory")
        entries = list(output.iterdir())
        if {p.name for p in entries} != {NAME, METADATA} or any(
            p.is_symlink() or not p.is_file() for p in entries
        ):
            raise ValueError("The existing upload directory contains different files")
        if (output / METADATA).read_bytes() != config:
            raise ValueError("The existing upload metadata differs")
        verify((output / NAME).read_bytes(), selection)

    if output.exists() or output.is_symlink():
        verify_existing()
    else:
        book = fetch(selection["url"])
        verify(book, selection)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as temp:
            new = Path(temp) / "bundle"
            new.mkdir()
            (new / NAME).write_bytes(book)
            (new / METADATA).write_bytes(config)
            try:
                new.rename(output)
            except OSError:
                if not output.is_dir():
                    raise
                verify_existing()
    return {"release": selection["release"], "notebook": selection["notebook"],
            "bytes": selection["size"], "kernel": settings["id"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--owner", required=True, help="Your Kaggle account slug")
    args = parser.parse_args()
    print(json.dumps(stage(args.output, args.owner, selected_release()), indent=2))
