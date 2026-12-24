"""Pack and restore the original local Mac cameras against a verified public recording."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import platform
import os
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from local_capture import HERE, REFERENCE_SHA, digest, zstd_members
from pack_pair import RECEIPTS, pack_pair
from linux import build
from audit_pair import audit
from closing import capture

NAMES = ("january-released", "january-trial")


def read(p):
    return json.loads(p.read_bytes())


def save(p, d):
    p.write_text(json.dumps(d, indent=2) + "\n")


def ledger(folder):
    turns = [json.loads(s) for s in (folder / "turns.jsonl").read_bytes().splitlines()]
    wanted = {t["image_sha256"] for t in turns} | {
        key for _, key in read(folder / "last-pair.json")
    }
    counts = read(folder / "camera-reference.json")
    reused = set(counts["reused"])
    new = set(counts["new"])
    if counts["reference"] != REFERENCE_SHA or reused & new or reused | new != wanted:
        raise ValueError(
            f"Reference does not account for every incoming picture in {folder.name}"
        )
    photos = folder / "decision-pictures"
    if {p.stem for p in photos.glob("*.jpg")} != new or not all(
        digest(photos / (key + ".jpg")) == key for key in new
    ):
        raise ValueError(f"Original new picture data differs in {folder.name}")
    return reused, new


def pack(games, output, attempt, stage_json):
    roles = {}
    files = []
    for name in NAMES:
        folder = games / name
        reused, new = ledger(folder)
        roles[name] = dict(reused_pictures=len(reused), new_pictures=len(new))
        files.extend(folder / f for f in (*RECEIPTS, "camera-reference.json"))
        files.extend(folder / "decision-pictures" / (k + ".jpg") for k in sorted(new))
    host = dict(
        os=platform.system(),
        machine=platform.machine(),
        version=platform.mac_ver()[0],
        run="local-mac-" + attempt,
        order=["released", "trial"],
        stage=read(stage_json),
        reference=REFERENCE_SHA,
        cameras=roles,
    )
    assert (host["os"], host["machine"]) == ("Darwin", "arm64")
    # Write only original regular files. The result is independent of Mac metadata and inodes.
    temp = output.with_suffix(".part")
    with (
        temp.open("wb") as out,
        subprocess.Popen(
            ["zstd", "-q", "-3", "-c"], stdin=subprocess.PIPE, stdout=out
        ) as compressor,
    ):
        with tarfile.open(fileobj=compressor.stdin, mode="w|") as tar:
            data = (json.dumps(host, indent=2) + "\n").encode()
            info = tarfile.TarInfo("host.json")
            info.size = len(data)
            tar.addfile(info, BytesIO(data))
            for path in files:
                info = tarfile.TarInfo(path.relative_to(games).as_posix())
                info.size = path.stat().st_size
                with path.open("rb") as src:
                    tar.addfile(info, src)
        compressor.stdin.close()
        if compressor.wait():
            raise RuntimeError("Compressing the Mac recording failed")
    temp.replace(output)
    return dict(
        asset=output.name, bytes=output.stat().st_size, sha256=digest(output), **host
    )


def restore(delta, delta_sha, earlier, dest):
    if digest(delta) != delta_sha or digest(earlier) != REFERENCE_SHA:
        raise ValueError("Compressed native recording or reference differs")
    dest.mkdir(parents=True)
    # Only the five original game receipts, camera map and new hash-named JPEGs are allowed.
    with zstd_members(delta) as tar:
        for m in tar:
            p = PurePosixPath(m.name)
            if m.isdir():
                continue
            if not m.isfile() or (
                p.parts != ("host.json",)
                and not (
                    len(p.parts) in (2, 3)
                    and p.parts[0] in NAMES
                    and (
                        (
                            len(p.parts) == 2
                            and p.parts[1] in (*RECEIPTS, "camera-reference.json")
                        )
                        or (
                            len(p.parts) == 3
                            and p.parts[1] == "decision-pictures"
                            and p.suffix == ".jpg"
                            and len(p.stem) == 64
                            and all(c in "0123456789abcdef" for c in p.stem)
                        )
                    )
                )
            ):
                raise ValueError(f"Unexpected Mac capture member {p}")
            path = dest / p.as_posix()
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                shutil.copyfileobj(tar.extractfile(m), out)
    needed = defaultdict(list)
    for name in NAMES:
        folder = dest / name
        (folder / "decision-pictures").mkdir(exist_ok=True)
        reused, _ = ledger(folder)
        for key in reused:
            needed[key].append(folder / "decision-pictures" / (key + ".jpg"))
    with zstd_members(earlier) as tar:
        for m in tar:
            p = PurePosixPath(m.name)
            if (
                len(p.parts) != 3
                or p.parts[1] != "decision-pictures"
                or not m.isfile()
                or p.stem not in needed
            ):
                continue
            data = tar.extractfile(m).read()
            assert sha256(data).hexdigest() == p.stem
            first, *rest = needed.pop(p.stem)
            first.write_bytes(data)
            for path in rest:
                path.hardlink_to(first)
    if needed:
        raise ValueError("The prior archive lacks referenced Mac pictures")


def verify_pair(root, delta, delta_sha, earlier, attempt):
    games = root / "games"
    restore(delta, delta_sha, earlier, games)
    stages = root / "players"
    stages.mkdir()
    build(stages, study=HERE, control=HERE / "control.json")
    evidence = root / "evidence"
    evidence.mkdir()
    score = audit(
        stages,
        games,
        "january",
        builds=HERE / "builds.json",
        schedule_file=HERE.parent / "january-schedule.json",
    )
    save(evidence / "scores.json", score)
    host = read(games / "host.json")
    host["reconstruction_run"] = os.environ.get("GITHUB_RUN_ID")
    host["delta"] = dict(asset=delta.name, sha256=delta_sha, bytes=delta.stat().st_size)
    save(evidence / "host.json", host)
    save(
        evidence / "archive.json",
        pack_pair(games, "january", evidence / (attempt + "-january.tar.zst")),
    )
    capture(root, "january", evidence / "closing.tar.gz")
    print(
        score["valid_comparison"],
        {r: score["comparison"][r]["best"] for r in ("release", "trial")},
    )


def verify(root, delta, delta_sha, earlier, attempt):
    if root.exists():
        raise FileExistsError(root)
    root.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=root.parent) as temporary:
        staging = Path(temporary) / "restored"
        verify_pair(staging, delta, delta_sha, earlier, attempt)
        staging.rename(root)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    packer = sub.add_parser("pack")
    for field in ("games", "output", "stage_json"):
        packer.add_argument(field, type=Path)
    verifier = sub.add_parser("verify")
    for field in ("root", "delta", "reference"):
        verifier.add_argument(field, type=Path)
    verifier.add_argument("sha256")
    for parser in (packer, verifier):
        parser.add_argument("--attempt", required=True, choices=("first", "repeat"))
    a = p.parse_args()
    if a.command == "pack":
        print(
            json.dumps(
                pack(
                    a.games.resolve(),
                    a.output.resolve(),
                    a.attempt,
                    a.stage_json.resolve(),
                ),
                indent=2,
            )
        )
    else:
        verify(
            a.root.resolve(),
            a.delta.resolve(),
            a.sha256,
            a.reference.resolve(),
            a.attempt,
        )
