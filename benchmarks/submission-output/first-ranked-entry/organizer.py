"""Compare the public Kaggle registry, scoring SDK and manifest with the files used in practice."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, is_zipfile

from kaggle.api.kaggle_api_extended import KaggleApi

PINS = Path(__file__).resolve().parents[1] / "public-roster/hosted-linux/inputs.json"
FILES = ("games.json", "assets.sha256", "dataset_provenance.json", "gga/scoring.py",
         "kaggle_evaluation/gga_gateway.py", "kaggle_evaluation/gga/gga_inference_server.py",
         "kaggle_evaluation/core/base_gateway.py")


def download(name):
    api = KaggleApi()
    api.authenticate()
    with TemporaryDirectory() as temp:
        api.competition_download_file("generalist-gaming-agent", name, path=temp, force=True, quiet=True)
        file, = [p for p in Path(temp).rglob("*") if p.is_file()]
        if is_zipfile(file):
            with ZipFile(file) as archive:
                member, = [n for n in archive.namelist() if Path(n).name == Path(name).name]
                return archive.read(member)
        return file.read_bytes()


def check(kit):
    pins = json.loads(PINS.read_bytes())["files"]
    for name, expected in pins.items():
        if sha256((kit / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Practice file differs from its release pin: {name}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        live = dict(zip(FILES, pool.map(download, FILES), strict=True))
    for name, data in live.items():
        if sha256(data).hexdigest() != pins[name]:
            raise ValueError(f"The public competition has changed: {name}")
    assets = {}
    for line in live["assets.sha256"].decode().splitlines():
        if line:
            digest, name = line.split(maxsplit=1)
            assets["assets/" + name] = digest
    pinned_assets = {k: v for k, v in pins.items() if k.startswith("assets/")}
    if assets != pinned_assets:
        raise ValueError("The public Kaggle asset manifest differs from the local practice assets")
    return {"pinned_local_files": len(pins), "game_assets_verified": len(assets),
            "live_files": {k: {"bytes": len(v), "sha256": sha256(v).hexdigest()} for k, v in live.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.kit), indent=2))
