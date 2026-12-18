"""Validate original game pictures against the policy ledger, displayed prices and actual debits."""

import argparse
import gzip
import json
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from fields import field_mask, read_number
from verify import GAMES, HERE, read


def catalog():
    rows = {}
    for path in sorted(GAMES.glob("*.json.gz")):
        record = read(path)
        for key in record["images"].values():
            rows.setdefault(key, [])
        name = path.name
        for turn, policy in zip(record["turns"], record["policy"], strict=True):
            cols = {}
            if photo := policy["picture"]:
                vals = policy["balances"]
                if vals and vals[0] is not None:
                    assert len(vals) == 1
                    build_stone = bool(
                        policy["before"]
                        and policy["before"]["action"] in ("inspect site", "build")
                    )
                    for x, value in zip((123, 416, 749), vals[0], strict=True):
                        use = "candidate" in name or (
                            "scoped" in name and x == 749 and build_stone
                        )
                        cols[(x, use)] = value
                rows[photo + ".jpg"].extend(cols.items())
            if offer := turn.get("cave_build_offer"):
                key = record["images"][offer["image"]]
                for x, field in ((123, "energy"), (416, "iron"), (749, "stone")):
                    rows[key].append(((x, True), offer[field]))
            if spend := turn.get("cave_build_spend"):
                rows[record["images"][spend["image"]]].append(
                    ((749, True), spend["stone_after"])
                )
    return rows


def verify(asset):
    manifest = read(HERE / "asset.json")
    assert (
        asset.stat().st_size == manifest["bytes"]
        and sha256(asset.read_bytes()).hexdigest() == manifest["sha256"]
    )
    facts = catalog()
    seen = set()
    checked = 0
    with tarfile.open(asset, "r|gz") as archive:
        for member in archive:
            assert member.isfile() and member.name in facts and member.name not in seen
            seen.add(member.name)
            raw = archive.extractfile(member).read()
            assert sha256(raw).hexdigest() == Path(member.name).stem
            tasks = set(facts[member.name])
            for (x, mode), value in tasks:
                assert (
                    read_number(field_mask(BytesIO(raw), x), 0, practice=mode) == value
                ), (member.name, x, mode, value)
            checked += len(tasks)
    assert seen == set(facts)
    return {"pictures": len(seen), "field_checks": checked}


def pack(asset, directory):
    with (
        asset.open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as gz,
        tarfile.open(fileobj=gz, mode="w|") as stream,
    ):
        for key in sorted(catalog()):
            data = (directory / key).read_bytes()
            assert sha256(data).hexdigest() == Path(key).stem
            info = tarfile.TarInfo(key)
            info.size = len(data)
            stream.addfile(info, BytesIO(data))
    manifest = {
        "name": asset.name,
        "bytes": asset.stat().st_size,
        "sha256": sha256(asset.read_bytes()).hexdigest(),
    }
    (HERE / "asset.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("--pack", type=Path, metavar="PICTURE_DIRECTORY")
    args = parser.parse_args()
    if args.pack:
        pack(args.asset, args.pack)
    print(json.dumps(verify(args.asset)))
