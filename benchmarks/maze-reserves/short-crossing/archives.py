"""Retain the candidate pictures once and reuse the selected diagnostic camera from its release."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from score import HERE, read, save
from camera_delta import compact


def prepare(pair, host_case, dest, *, use_difference=False):
    archive = run_path(str(HERE.parent / "repeated-walk/archive.py"))
    manifest = archive["prepare"](pair, host_case, dest)
    manifest["external"] = {}
    if host_case == "ubuntu-diagnostic":
        old = read(HERE.parent / "repeated-walk/archives.json")
        original = old["pairs"]["ubuntu-nov20"]["parent-decisions.zst"]
        pin = old["files"][original]
        name = manifest["sources"]["parent-decisions.zst"]
        if manifest["files"][name] != {k: pin[k] for k in ("bytes","sha256")}:
            raise ValueError("Original diagnostic camera differs from its public release")
        manifest["sources"] = {k: original if v == name else v for k,v in manifest["sources"].items()}
        del manifest["files"][name]
        manifest["external"][original] = pin
        (dest/name).unlink()
    if use_difference:
        compact(pair, dest, manifest)
    save(dest / (host_case + "-archives.json"), manifest)
    return manifest


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("pair", type=Path)
    cli.add_argument("host_case")
    cli.add_argument("dest", type=Path)
    cli.add_argument("--compact", action="store_true", help="Keep a verified camera difference when smaller")
    args = cli.parse_args()
    prepare(args.pair, args.host_case, args.dest, use_difference=args.compact)
