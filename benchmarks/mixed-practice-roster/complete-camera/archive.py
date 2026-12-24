"""Pack a new Mac camera against the published mixed roster, then restore it independently."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
from runpy import run_path
import shutil
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def link_or_copy(source, target):
    try:
        os.link(source, target)
    except OSError:
        shutil.copyfile(source, target)


def pack(camera, earlier, output):
    reused = {}
    shared_bytes = context_bytes = images = 0
    if output.exists():
        raise FileExistsError(output)
    with TemporaryDirectory(dir=output.parent) as scratch:
        root = Path(scratch)
        for path in sorted(camera.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(camera)
            if any(part in ("opening", "shared", "__pycache__") for part in rel.parts):
                continue
            if "notebook" in rel.parts and path.name not in (
                "server.log",
                "listening.json",
            ):
                continue
            if path.name == "camera-requests.jsonl":
                context_bytes += path.stat().st_size
            if path.parent.name == "pictures" and path.suffix == ".jpg":
                images += 1
                if digest(path) != path.stem:
                    raise ValueError(f"Bad original picture: {rel}")
                old = earlier / rel
                if old.is_file() and old.read_bytes() == path.read_bytes():
                    reused.setdefault(path.parent.parent.name, []).append(path.name)
                    shared_bytes += path.stat().st_size
                    continue
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            link_or_copy(path, target)
        (root / "reused-pictures.json").write_text(
            json.dumps(reused, separators=(",", ":")) + "\n"
        )
        receipt = run_path(str(PARENT / "evidence.py"))["archive"](root, output)
    receipt.update(
        shared_picture_files=sum(map(len, reused.values())),
        shared_picture_bytes=shared_bytes,
        all_picture_files=images,
        context_index_bytes=context_bytes,
    )
    return receipt


def verify_file(path, expected):
    if (
        path.stat().st_size != expected["archive_bytes"]
        or digest(path) != expected["sha256"]
    ):
        raise ValueError(f"Released archive differs: {path.name}")


def restore(base, delta, output):
    receipts = json.loads((HERE / "archives.json").read_bytes())
    verify_file(delta, receipts["mac-context.tar.gz"])
    verify_file(base, json.loads((PARENT / "archives.json").read_bytes())["mac.tar.gz"])
    output.mkdir(parents=True, exist_ok=False)
    try:
        with TemporaryDirectory(dir=output.parent) as scratch:
            reference = Path(scratch)
            with tarfile.open(base) as bundle:
                bundle.extractall(reference, filter="data")
            with tarfile.open(delta) as bundle:
                bundle.extractall(output, filter="data")
            reused = json.loads((output / "reused-pictures.json").read_bytes())
            for game, names in reused.items():
                if not re.fullmatch("[a-zA-Z0-9_-]+", game):
                    raise ValueError("Invalid camera episode")
                directory = Path("games") / game / "pictures"
                (output / directory).mkdir(parents=True, exist_ok=True)
                for name in names:
                    if not re.fullmatch(r"[a-f0-9]{64}\.jpg", name):
                        raise ValueError("Invalid picture name")
                    old = reference / "trial" / directory / name
                    target = output / directory / name
                    if target.exists() or digest(old) != Path(name).stem:
                        raise ValueError(f"Different earlier picture: {name}")
                    link_or_copy(old, target)
    except BaseException:
        shutil.rmtree(output)
        raise


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="operation", required=True)
    for label, args in (
        ("pack", ("camera", "earlier", "output")),
        ("restore", ("base", "delta", "output")),
    ):
        cmd = stages.add_parser(label)
        for arg in args:
            cmd.add_argument(arg, type=Path)
    a = parser.parse_args()
    if a.operation == "pack":
        print(json.dumps(pack(a.camera, a.earlier, a.output), indent=2))
    else:
        restore(a.base, a.delta, a.output)
