"""Restore one public live-game pair, verify every JPEG and reproduce the published comparison."""
from argparse import ArgumentParser
import json
from pathlib import Path
import tarfile

from live import HERE, compare
from hashlib import file_digest


def restore(host, assets, work):
    manifest = json.loads((HERE / "live-archives.json").read_bytes())
    mapping = manifest["hosts"][host]
    for name in {mapping["records"], *mapping["cameras"].values()}:
        path = assets / name
        pin = manifest["files"][name]
        with path.open("rb") as data:
            if path.stat().st_size != pin["bytes"] or file_digest(data, "sha256").hexdigest() != pin["sha256"]:
                raise ValueError(f"Unexpected live-game archive: {name}")
    work.mkdir(parents=True)
    records = work / "records"
    with tarfile.open(assets/mapping["records"]) as tar:
        tar.extractall(records, filter="data")
    (work/"games").symlink_to("records",target_is_directory=True)
    for role, name in mapping["cameras"].items():
        (records/role/"decisions.zst").symlink_to((assets/name).resolve())
    comparison = compare(work)
    if comparison != json.loads((HERE / f"{host}-live.json").read_bytes()):
        raise ValueError("Restored observations differ from the first game pair")
    return comparison


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("host",choices=("mac","ubuntu"))
    cli.add_argument("assets",type=Path)
    cli.add_argument("work",type=Path)
    a=cli.parse_args()
    result=restore(a.host,a.assets.resolve(),a.work.resolve())
    print(result["passed"],result["matches"])
