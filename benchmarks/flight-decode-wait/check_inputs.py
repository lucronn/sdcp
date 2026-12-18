"""Check the downloadable pictures against the qualifying games and the matching Linux pilot."""

import argparse
import json
import tarfile
from hashlib import sha256
from pathlib import Path

from verify import HERE, read

JOURNALS = {"mac": "mac-game", "linux": "linux-game", "pilot-linux": "pilot-linux"}


def verify_asset(asset):
    manifest = read(HERE / "asset.json")
    assert asset.stat().st_size == manifest["bytes"]
    assert sha256(asset.read_bytes()).hexdigest() == manifest["sha256"]
    expected = {}
    for host, source in JOURNALS.items():
        rows = read(HERE / (source + ".json.gz"))["captured"]
        expected[host] = {r["obs"]["image"] for r in rows}
        for r in rows:
            for key in ("frames", "history"):
                expected[host].update(h for _, h in r["obs"][key])
    with tarfile.open(asset, "r:gz") as archive:
        entries = {member.name: member for member in archive.getmembers()}
        wanted = {
            f"{host}/capture/images/{h}.jpg"
            for host, images in expected.items()
            for h in images
        }
        wanted.update(f"{host}/capture/turns.jsonl" for host in expected)
        assert wanted == set(entries) and len(archive.getmembers()) == len(wanted)
        seen = {}
        for host, source in JOURNALS.items():
            path = f"{host}/capture/turns.jsonl"
            assert entries[path].isfile()
            journal = [json.loads(line) for line in archive.extractfile(path)]
            assert journal == read(HERE / (source + ".json.gz"))["captured"]
            for h in sorted(expected[host]):
                name = f"{host}/capture/images/{h}.jpg"
                member = entries[name]
                if member.islnk():
                    assert h in seen and member.linkname == seen[h]
                else:
                    assert (
                        member.isfile()
                        and sha256(archive.extractfile(member).read()).hexdigest() == h
                    )
                    seen[h] = name
    return {host: len(images) for host, images in expected.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    args = parser.parse_args()
    print(verify_asset(args.asset))
