"""Retain the candidate pictures once and reuse the selected diagnostic camera from its release."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

from score import HERE, read, save
from camera_delta import compact


def assemble(pair, host_case, dest, use_difference, release):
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
        index = dict(pairs={host_case: manifest["sources"]},
                     files={name: {**pin, "release": release} for name, pin in manifest["files"].items()})
        index["files"].update(manifest["external"])
        if manifest.get("virtual"):
            index["virtual"] = manifest["virtual"]
        save(dest / (host_case + "-index.json"), index)
    save(dest / (host_case + "-archives.json"), manifest)
    return manifest


def prepare(pair, host_case, dest, *, use_difference=True, release=None):
    if dest.exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as workspace:
        stage = Path(workspace) / "release"
        manifest = assemble(pair, host_case, stage, use_difference, release or read(HERE / "candidate.json")["release"])
        stage.rename(dest)
    return manifest


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("pair", type=Path)
    cli.add_argument("host_case")
    cli.add_argument("dest", type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--compact", dest="compact", action="store_true", help="Store a smaller verified difference (default)")
    mode.add_argument("--full", dest="compact", action="store_false", help="Write the original full-file manifest")
    cli.set_defaults(compact=True)
    cli.add_argument("--release", help="GitHub release tag for newly retained files in the download index")
    args = cli.parse_args()
    prepare(args.pair, args.host_case, args.dest, use_difference=args.compact, release=args.release)
